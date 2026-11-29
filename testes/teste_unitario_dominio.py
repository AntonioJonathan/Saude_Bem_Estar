"""Testes unitários (Caixa-Branca) para segurança, cálculos e regras de domínio."""

import pytest

from aplicacao.modulos.autenticacao.modelos import Profissional, Usuario
from aplicacao.modulos.profissional.modelos import (
    STATUS_CANCELADO,
    STATUS_CONFIRMADO,
    STATUS_PENDENTE,
    Agendamento,
)
from aplicacao.modulos.rotina.modelos import Refeicao, Treino
from aplicacao.modulos.rotina.servico import calcular_balanco_calorico
from aplicacao.nucleo.excecoes import ErroNaoAutorizado, ErroValidacao
from aplicacao.nucleo.seguranca import (
    criar_token_acesso,
    decodificar_token_acesso,
    gerar_hash_senha,
    verificar_senha,
)


def teste_hash_e_verificacao_de_senha() -> None:
    senha_plana = "SenhaForte@2026"
    senha_hash = gerar_hash_senha(senha_plana)

    assert senha_hash != senha_plana
    assert senha_hash.startswith("pbkdf2_sha256$")
    assert verificar_senha(senha_plana, senha_hash) is True
    assert verificar_senha("SenhaErrada", senha_hash) is False
    assert verificar_senha(senha_plana, "formato-invalido") is False


def teste_criacao_e_validacao_jwt() -> None:
    token = criar_token_acesso(
        id_ator=42, tipo_perfil="usuario", email="aluno@ufpi.edu.br"
    )
    carga = decodificar_token_acesso(token)

    assert carga["sub"] == "42"
    assert carga["tipo_perfil"] == "usuario"
    assert carga["email"] == "aluno@ufpi.edu.br"

    partes = token.split(".")
    token_adulterado = f"{partes[0]}.{partes[1]}.assinatura_falsa"
    with pytest.raises(ErroNaoAutorizado):
        decodificar_token_acesso(token_adulterado)

    token_expirado = criar_token_acesso(
        id_ator=42,
        tipo_perfil="usuario",
        email="aluno@ufpi.edu.br",
        tempo_vida_segundos=-1,
    )
    with pytest.raises(ErroNaoAutorizado):
        decodificar_token_acesso(token_expirado)

    with pytest.raises(ErroNaoAutorizado):
        decodificar_token_acesso("token.invalido")


def teste_calcular_balanco_calorico_e_macronutrientes() -> None:
    resumo_vazio = calcular_balanco_calorico([], [])
    assert resumo_vazio["ingestao_calorica_kcal"] == 0.0
    assert resumo_vazio["gasto_calorico_concluido_kcal"] == 0.0
    assert resumo_vazio["balanco_calorico_kcal"] == 0.0

    treinos = [
        Treino(1, 1, "Musculação A", None, "2026-11-28", 60.0, 350.0, True),
        Treino(2, 1, "Corrida", None, "2026-11-28", 0.0, 450.0, False),
    ]
    refeicoes = [
        Refeicao(
            1, 1, "Almoço", "Almoço", "2026-11-28", 700.0, 45.0, 80.0, 20.0
        ),
        Refeicao(
            2, 1, "Jantar", "Jantar", "2026-11-28", 500.0, 35.0, 50.0, 15.0
        ),
    ]

    resumo = calcular_balanco_calorico(treinos, refeicoes)
    assert resumo["ingestao_calorica_kcal"] == 1200.0
    assert resumo["gasto_calorico_kcal"] == 800.0
    assert resumo["gasto_calorico_concluido_kcal"] == 350.0
    assert resumo["balanco_calorico_kcal"] == 850.0
    assert resumo["proteinas_g"] == 80.0
    assert resumo["carboidratos_g"] == 130.0
    assert resumo["gorduras_g"] == 35.0


def teste_transicoes_de_status_agendamento() -> None:
    agendamento = Agendamento.criar_agendamento(
        usuario_id=1,
        profissional_id=2,
        data_hora="2026-12-01T14:00",
    )
    assert agendamento.status == STATUS_PENDENTE

    profissional = Profissional(
        id_profissional=2,
        nome="Dra. Ana",
        email="ana@ufpi.edu.br",
        senha_hash=gerar_hash_senha("123456"),
        registro_profissional="CRN-1234",
        especialidade="Nutrição",
    )
    profissional.confirmar_agendamento(agendamento)
    assert agendamento.status == STATUS_CONFIRMADO

    with pytest.raises(ErroValidacao):
        agendamento.atualizar_status(STATUS_CONFIRMADO)

    agendamento.atualizar_status(STATUS_CANCELADO)
    assert agendamento.status == STATUS_CANCELADO

    with pytest.raises(ErroValidacao):
        agendamento.atualizar_status(STATUS_CONFIRMADO)


def teste_entidade_usuario_autenticar_e_solicitar_dados() -> None:
    usuario = Usuario(
        id_usuario=10,
        nome="João",
        email="joao@ufpi.edu.br",
        senha_hash=gerar_hash_senha("minhasenha"),
    )
    assert usuario.autenticar("minhasenha") is True
    assert usuario.autenticar("errada") is False
    dados = usuario.solicitar_agendamento_dados(3, "2026-12-02T09:00")
    assert dados == {
        "usuario_id": 10,
        "profissional_id": 3,
        "data_hora": "2026-12-02T09:00",
    }