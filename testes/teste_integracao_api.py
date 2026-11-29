"""Testes de integração e sistema (CT01 a CT10) rastreados aos requisitos."""

import sqlite3
import time
from pathlib import Path

from fastapi.testclient import TestClient


def _cadastrar_e_logar_usuario(
    cliente: TestClient,
    nome: str = "Carlos Silva",
    email: str = "carlos@ufpi.edu.br",
    senha: str = "Senha@123",
) -> tuple[dict, str]:
    resp_cad = cliente.post(
        "/autenticacao/usuarios",
        json={
            "nome": nome,
            "email": email,
            "senha": senha,
            "peso_kg": 76.5,
            "altura_cm": 175.0,
            "objetivo": "Hipertrofia",
        },
    )
    assert resp_cad.status_code == 201
    resp_login = cliente.post(
        "/autenticacao/login", json={"email": email, "senha": senha}
    )
    assert resp_login.status_code == 200
    corpo = resp_login.json()
    return corpo["perfil"], corpo["token_acesso"]


def _cadastrar_e_logar_profissional(
    cliente: TestClient,
    nome: str = "Dra. Mariana Costa",
    email: str = "mariana@ufpi.edu.br",
    senha: str = "Prof@123",
    registro: str = "CRN-9988",
    especialidade: str = "Nutrição Esportiva",
) -> tuple[dict, str]:
    resp_cad = cliente.post(
        "/autenticacao/profissionais",
        json={
            "nome": nome,
            "email": email,
            "senha": senha,
            "registro_profissional": registro,
            "especialidade": especialidade,
        },
    )
    assert resp_cad.status_code == 201
    resp_login = cliente.post(
        "/autenticacao/login", json={"email": email, "senha": senha}
    )
    assert resp_login.status_code == 200
    corpo = resp_login.json()
    return corpo["perfil"], corpo["token_acesso"]


def _cabecalho_autorizacao(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def teste_ct01_cadastro_login_perfis_e_hash_no_banco(
    cliente: TestClient, caminho_banco: Path
) -> None:
    """CT01 (RF01, RNF02): Cadastro, login, atualização de perfil e senha com hash."""
    usuario, token_usuario = _cadastrar_e_logar_usuario(cliente)
    profissional, token_prof = _cadastrar_e_logar_profissional(cliente)

    assert "senha" not in usuario
    assert "senha_hash" not in usuario
    assert profissional["registro_profissional"] == "CRN-9988"

    # Inspeção direta no SQLite: zero senhas em texto claro
    conexao = sqlite3.connect(str(caminho_banco))
    linha_user = conexao.execute(
        "SELECT senha_hash FROM usuarios WHERE id = ?", (usuario["id"],)
    ).fetchone()
    linha_prof = conexao.execute(
        "SELECT senha_hash FROM profissionais WHERE id = ?",
        (profissional["id"],),
    ).fetchone()
    conexao.close()

    assert linha_user is not None and linha_user[0].startswith("pbkdf2_sha256$")
    assert "Senha@123" not in linha_user[0]
    assert linha_prof is not None and linha_prof[0].startswith("pbkdf2_sha256$")
    assert "Prof@123" not in linha_prof[0]

    # E-mail duplicado e registro duplicado bloqueados com 409
    dup_user = cliente.post(
        "/autenticacao/usuarios",
        json={"nome": "Outro", "email": "carlos@ufpi.edu.br", "senha": "123456"},
    )
    assert dup_user.status_code == 409

    dup_reg = cliente.post(
        "/autenticacao/profissionais",
        json={
            "nome": "Outro Prof",
            "email": "outro@ufpi.edu.br",
            "senha": "123456",
            "registro_profissional": "CRN-9988",
            "especialidade": "Educação Física",
        },
    )
    assert dup_reg.status_code == 409

    # Consulta /autenticacao/eu, atualização e listagem de profissionais
    eu = cliente.get(
        "/autenticacao/eu", headers=_cabecalho_autorizacao(token_usuario)
    )
    assert eu.status_code == 200
    assert eu.json()["email"] == "carlos@ufpi.edu.br"

    atualizado = cliente.put(
        "/autenticacao/eu",
        json={"peso_kg": 78.0, "objetivo": "Definição"},
        headers=_cabecalho_autorizacao(token_usuario),
    )
    assert atualizado.status_code == 200
    assert atualizado.json()["peso_kg"] == 78.0
    assert atualizado.json()["objetivo"] == "Definição"

    eu_prof = cliente.get(
        "/autenticacao/eu", headers=_cabecalho_autorizacao(token_prof)
    )
    assert eu_prof.status_code == 200
    assert eu_prof.json()["tipo_perfil"] == "profissional"

    lista_profs = cliente.get("/autenticacao/profissionais")
    assert lista_profs.status_code == 200
    assert len(lista_profs.json()) == 1


def teste_ct02_seguranca_autenticacao_e_autorizacao_entre_perfis(
    cliente: TestClient,
) -> None:
    """CT02 (RF01, RNF02): Bloqueio de senha errada, sem token e violação de perfil."""
    _, token_usuario = _cadastrar_e_logar_usuario(cliente)
    profissional, _ = _cadastrar_e_logar_profissional(cliente)

    resp_errada = cliente.post(
        "/autenticacao/login",
        json={"email": "carlos@ufpi.edu.br", "senha": "SenhaIncorreta"},
    )
    assert resp_errada.status_code == 401

    resp_sem_token = cliente.get("/painel")
    assert resp_sem_token.status_code == 401

    resp_ag = cliente.post(
        "/agendamentos",
        json={
            "profissional_id": profissional["id"],
            "data_hora": "2026-12-05T10:00",
        },
        headers=_cabecalho_autorizacao(token_usuario),
    )
    assert resp_ag.status_code == 201
    ag_id = resp_ag.json()["agendamento"]["id"]

    # Usuário comum tentando confirmar agendamento (rota exclusiva de profissional)
    violacao_confirmar = cliente.patch(
        f"/agendamentos/{ag_id}/confirmar",
        headers=_cabecalho_autorizacao(token_usuario),
    )
    assert violacao_confirmar.status_code == 403

    # Usuário comum tentando listar notificações de profissional
    violacao_notif = cliente.get(
        "/notificacoes", headers=_cabecalho_autorizacao(token_usuario)
    )
    assert violacao_notif.status_code == 403


def teste_ct03_crud_treinos_e_analise_valor_limite(
    cliente: TestClient,
) -> None:
    """CT03 (RF02): CRUD de treinos e Análise de Valor Limite em gasto calórico."""
    _, token = _cadastrar_e_logar_usuario(cliente)
    cabecalhos = _cabecalho_autorizacao(token)

    for gasto_invalido in (0, 5001):
        resp = cliente.post(
            "/treinos",
            json={
                "titulo": "Treino Inválido",
                "data_treino": "2026-11-28",
                "carga_kg": 40,
                "gasto_calorico_kcal": gasto_invalido,
            },
            headers=cabecalhos,
        )
        assert resp.status_code == 422

    t_min = cliente.post(
        "/treinos",
        json={
            "titulo": "Alongamento Leve",
            "data_treino": "2026-11-28",
            "carga_kg": 0,
            "gasto_calorico_kcal": 1,
        },
        headers=cabecalhos,
    )
    assert t_min.status_code == 201

    t_max = cliente.post(
        "/treinos",
        json={
            "titulo": "Treino Extremo",
            "descricao": "Série completa",
            "data_treino": "2026-11-28",
            "carga_kg": 100,
            "gasto_calorico_kcal": 5000,
        },
        headers=cabecalhos,
    )
    assert t_max.status_code == 201
    treino_id = t_max.json()["id"]

    lista = cliente.get("/treinos?data=2026-11-28", headers=cabecalhos)
    assert lista.status_code == 200
    assert len(lista.json()) == 2

    atualizado = cliente.put(
        f"/treinos/{treino_id}",
        json={"carga_kg": 110.0, "gasto_calorico_kcal": 450.0},
        headers=cabecalhos,
    )
    assert atualizado.status_code == 200
    assert atualizado.json()["carga_kg"] == 110.0

    concluir = cliente.patch(
        f"/treinos/{treino_id}/concluir", headers=cabecalhos
    )
    assert concluir.status_code == 200
    assert concluir.json()["concluido"] is True

    excluir = cliente.delete(f"/treinos/{treino_id}", headers=cabecalhos)
    assert excluir.status_code == 204

    lista_apos = cliente.get("/treinos?data=2026-11-28", headers=cabecalhos)
    assert len(lista_apos.json()) == 1


def teste_ct04_crud_refeicoes_e_valor_limite(cliente: TestClient) -> None:
    """CT04 (RF02): CRUD do diário alimentar e Análise de Valor Limite."""
    _, token = _cadastrar_e_logar_usuario(cliente)
    cabecalhos = _cabecalho_autorizacao(token)

    for cal_invalida in (0, 10001):
        resp = cliente.post(
            "/refeicoes",
            json={
                "nome": "Refeição Inválida",
                "tipo_refeicao": "Almoço",
                "data_refeicao": "2026-11-28",
                "calorias_kcal": cal_invalida,
            },
            headers=cabecalhos,
        )
        assert resp.status_code == 422

    criada = cliente.post(
        "/refeicoes",
        json={
            "nome": "Frango com arroz integral",
            "tipo_refeicao": "Almoço",
            "data_refeicao": "2026-11-28",
            "calorias_kcal": 620.0,
            "proteinas_g": 48.0,
            "carboidratos_g": 65.0,
            "gorduras_g": 14.0,
        },
        headers=cabecalhos,
    )
    assert criada.status_code == 201
    ref_id = criada.json()["id"]

    lista = cliente.get("/refeicoes?data=2026-11-28", headers=cabecalhos)
    assert lista.status_code == 200
    assert len(lista.json()) == 1

    atualizada = cliente.put(
        f"/refeicoes/{ref_id}",
        json={"calorias_kcal": 650.0, "proteinas_g": 50.0},
        headers=cabecalhos,
    )
    assert atualizada.status_code == 200
    assert atualizada.json()["calorias_kcal"] == 650.0

    excluida = cliente.delete(f"/refeicoes/{ref_id}", headers=cabecalhos)
    assert excluida.status_code == 204
    assert (
        cliente.get("/refeicoes?data=2026-11-28", headers=cabecalhos).json()
        == []
    )


def teste_ct05_painel_unico_centralizacao_e_balanco_calorico(
    cliente: TestClient,
) -> None:
    """CT05 (RF03): Painel único cruza treinos, dieta, agendamentos e alertas."""
    _, token = _cadastrar_e_logar_usuario(cliente)
    prof, _ = _cadastrar_e_logar_profissional(cliente)
    cabecalhos = _cabecalho_autorizacao(token)

    t1 = cliente.post(
        "/treinos",
        json={
            "titulo": "Treino Superior",
            "data_treino": "2026-11-28",
            "carga_kg": 50,
            "gasto_calorico_kcal": 300,
        },
        headers=cabecalhos,
    ).json()
    cliente.patch(f"/treinos/{t1['id']}/concluir", headers=cabecalhos)

    cliente.post(
        "/refeicoes",
        json={
            "nome": "Vitamina Proteica",
            "tipo_refeicao": "Café da Manhã",
            "data_refeicao": "2026-11-28",
            "calorias_kcal": 450,
            "proteinas_g": 32,
            "carboidratos_g": 45,
            "gorduras_g": 12,
        },
        headers=cabecalhos,
    )

    cliente.post(
        "/agendamentos",
        json={
            "profissional_id": prof["id"],
            "data_hora": "2026-11-28T16:00",
        },
        headers=cabecalhos,
    )

    painel = cliente.get("/painel?data=2026-11-28", headers=cabecalhos)
    assert painel.status_code == 200
    dados = painel.json()

    assert dados["data"] == "2026-11-28"
    assert dados["resumo_calorico"]["ingestao_calorica_kcal"] == 450.0
    assert dados["resumo_calorico"]["gasto_calorico_concluido_kcal"] == 300.0
    assert dados["resumo_calorico"]["balanco_calorico_kcal"] == 150.0
    assert dados["resumo_calorico"]["proteinas_g"] == 32.0
    assert len(dados["treinos"]) == 1
    assert len(dados["refeicoes"]) == 1
    assert len(dados["agendamentos"]) == 1
    assert len(dados["alertas"]) >= 1


def teste_ct06_fluxo_completo_agendamento_diagrama_sequencia(
    cliente: TestClient,
) -> None:
    """CT06 (RF04): solicitarAgendamento -> Pendente -> notificação -> confirmarAgendamento."""
    _, token_user = _cadastrar_e_logar_usuario(cliente)
    prof, token_prof = _cadastrar_e_logar_profissional(cliente)

    solicitar = cliente.post(
        "/agendamentos",
        json={
            "profissional_id": prof["id"],
            "data_hora": "2026-12-10T15:00",
            "observacao": "Avaliação nutricional inicial",
        },
        headers=_cabecalho_autorizacao(token_user),
    )
    assert solicitar.status_code == 201
    resp_json = solicitar.json()
    assert resp_json["mensagem"] == "Aguardando Confirmação"
    assert resp_json["agendamento"]["status"] == "Pendente"
    ag_id = resp_json["agendamento"]["id"]

    notificacoes = cliente.get(
        "/notificacoes", headers=_cabecalho_autorizacao(token_prof)
    )
    assert notificacoes.status_code == 200
    assert len(notificacoes.json()) == 1
    assert notificacoes.json()[0]["agendamento_id"] == ag_id

    confirmar = cliente.patch(
        f"/agendamentos/{ag_id}/confirmar",
        headers=_cabecalho_autorizacao(token_prof),
    )
    assert confirmar.status_code == 200
    assert confirmar.json()["status"] == "Confirmado"

    lista_user = cliente.get(
        "/agendamentos", headers=_cabecalho_autorizacao(token_user)
    )
    assert lista_user.status_code == 200
    assert lista_user.json()[0]["status"] == "Confirmado"


def teste_ct07_tabela_decisao_conflito_horario_e_cancelamento(
    cliente: TestClient,
) -> None:
    """CT07 (RF04): Impede conflito de horário e libera após cancelamento."""
    _, token_u1 = _cadastrar_e_logar_usuario(
        cliente, nome="Aluno 1", email="aluno1@ufpi.edu.br"
    )
    _, token_u2 = _cadastrar_e_logar_usuario(
        cliente, nome="Aluno 2", email="aluno2@ufpi.edu.br"
    )
    prof1, _ = _cadastrar_e_logar_profissional(
        cliente,
        nome="Prof 1",
        email="prof1@ufpi.edu.br",
        registro="CREF-111",
        especialidade="Educação Física",
    )
    _, token_prof2 = _cadastrar_e_logar_profissional(
        cliente,
        nome="Prof 2",
        email="prof2@ufpi.edu.br",
        registro="CREF-222",
        especialidade="Educação Física",
    )

    ag1 = cliente.post(
        "/agendamentos",
        json={
            "profissional_id": prof1["id"],
            "data_hora": "2026-12-11T09:00",
        },
        headers=_cabecalho_autorizacao(token_u1),
    )
    assert ag1.status_code == 201
    ag1_id = ag1.json()["agendamento"]["id"]

    conflito = cliente.post(
        "/agendamentos",
        json={
            "profissional_id": prof1["id"],
            "data_hora": "2026-12-11T09:00",
        },
        headers=_cabecalho_autorizacao(token_u2),
    )
    assert conflito.status_code == 409

    outro_prof = cliente.patch(
        f"/agendamentos/{ag1_id}/confirmar",
        headers=_cabecalho_autorizacao(token_prof2),
    )
    assert outro_prof.status_code == 403

    cancelar = cliente.patch(
        f"/agendamentos/{ag1_id}/cancelar",
        headers=_cabecalho_autorizacao(token_u1),
    )
    assert cancelar.status_code == 200
    assert cancelar.json()["status"] == "Cancelado"

    novo_ag = cliente.post(
        "/agendamentos",
        json={
            "profissional_id": prof1["id"],
            "data_hora": "2026-12-11T09:00",
        },
        headers=_cabecalho_autorizacao(token_u2),
    )
    assert novo_ag.status_code == 201


def teste_ct08_automacao_de_alertas_diarios(cliente: TestClient) -> None:
    """CT08 (RF05): Geração automática de alertas de treino, dieta e agenda."""
    _, token = _cadastrar_e_logar_usuario(cliente)
    prof, _ = _cadastrar_e_logar_profissional(cliente)
    cabecalhos = _cabecalho_autorizacao(token)

    cliente.post(
        "/treinos",
        json={
            "titulo": "Corrida Matinal",
            "data_treino": "2026-11-29",
            "carga_kg": 0,
            "gasto_calorico_kcal": 350,
        },
        headers=cabecalhos,
    )
    cliente.post(
        "/agendamentos",
        json={
            "profissional_id": prof["id"],
            "data_hora": "2026-11-29T11:00",
        },
        headers=cabecalhos,
    )

    alertas = cliente.get("/alertas?data=2026-11-29", headers=cabecalhos)
    assert alertas.status_code == 200
    tipos = {item["tipo"] for item in alertas.json()}
    assert "treino_pendente" in tipos
    assert "diario_alimentar_vazio" in tipos
    assert "agendamento_pendente" in tipos


def teste_ct09_eficiencia_de_desempenho_tempo_resposta(
    cliente: TestClient,
) -> None:
    """CT09 (RNF03): Requisições críticas respondem em bem menos de 2 segundos."""
    _, token = _cadastrar_e_logar_usuario(cliente)
    cabecalhos = _cabecalho_autorizacao(token)

    tempos: list[float] = []
    for _ in range(10):
        inicio = time.perf_counter()
        resp = cliente.get("/painel?data=2026-11-28", headers=cabecalhos)
        duracao = time.perf_counter() - inicio
        assert resp.status_code == 200
        tempos.append(duracao)

    assert max(tempos) < 2.0


def teste_ct10_isolamento_de_dados_entre_usuarios(cliente: TestClient) -> None:
    """CT10 (RNF02): Usuário B não acessa nem altera recursos do Usuário A."""
    _, token_a = _cadastrar_e_logar_usuario(
        cliente, nome="Usuario A", email="usera@ufpi.edu.br"
    )
    _, token_b = _cadastrar_e_logar_usuario(
        cliente, nome="Usuario B", email="userb@ufpi.edu.br"
    )
    prof, _ = _cadastrar_e_logar_profissional(cliente)

    treino_a = cliente.post(
        "/treinos",
        json={
            "titulo": "Treino Privado A",
            "data_treino": "2026-11-28",
            "carga_kg": 30,
            "gasto_calorico_kcal": 250,
        },
        headers=_cabecalho_autorizacao(token_a),
    ).json()

    ag_a = cliente.post(
        "/agendamentos",
        json={
            "profissional_id": prof["id"],
            "data_hora": "2026-12-15T10:00",
        },
        headers=_cabecalho_autorizacao(token_a),
    ).json()["agendamento"]

    resp_upd = cliente.put(
        f"/treinos/{treino_a['id']}",
        json={"titulo": "Invadido"},
        headers=_cabecalho_autorizacao(token_b),
    )
    assert resp_upd.status_code == 403

    resp_del = cliente.delete(
        f"/treinos/{treino_a['id']}", headers=_cabecalho_autorizacao(token_b)
    )
    assert resp_del.status_code == 403

    resp_ag = cliente.get(
        f"/agendamentos/{ag_a['id']}", headers=_cabecalho_autorizacao(token_b)
    )
    assert resp_ag.status_code == 403