"""Camada Serviço do módulo de Automação e Rotina."""

from typing import Any, Protocol

from aplicacao.modulos.profissional.servico import serializar_agendamento
from aplicacao.modulos.rotina.modelos import (
    Alerta,
    Refeicao,
    RefeicaoAtualizacao,
    RefeicaoCadastro,
    Treino,
    TreinoAtualizacao,
    TreinoCadastro,
)
from aplicacao.modulos.rotina.repositorio import RotinaRepositorio
from aplicacao.nucleo.excecoes import ErroNaoEncontrado, ErroProibido


class LeitorAgendamentos(Protocol):
    """Interface desacoplada para consultar agendamentos do usuário."""

    def listar_por_usuario(
        self, usuario_id: int, prefixo_data: str | None = None
    ) -> list[Any]: ...


def _serializar_treino(treino: Treino) -> dict[str, Any]:
    return {
        "id": treino.id_treino,
        "usuario_id": treino.usuario_id,
        "titulo": treino.titulo,
        "descricao": treino.descricao,
        "data_treino": treino.data_treino,
        "carga_kg": treino.carga_kg,
        "gasto_calorico_kcal": treino.gasto_calorico_kcal,
        "concluido": treino.concluido,
        "criado_em": treino.criado_em,
    }


def _serializar_refeicao(refeicao: Refeicao) -> dict[str, Any]:
    return {
        "id": refeicao.id_refeicao,
        "usuario_id": refeicao.usuario_id,
        "nome": refeicao.nome,
        "tipo_refeicao": refeicao.tipo_refeicao,
        "data_refeicao": refeicao.data_refeicao,
        "calorias_kcal": refeicao.calorias_kcal,
        "proteinas_g": refeicao.proteinas_g,
        "carboidratos_g": refeicao.carboidratos_g,
        "gorduras_g": refeicao.gorduras_g,
        "criado_em": refeicao.criado_em,
    }


def _serializar_alerta(alerta: Alerta) -> dict[str, str]:
    return {
        "tipo": alerta.tipo,
        "prioridade": alerta.prioridade,
        "mensagem": alerta.mensagem,
    }


def calcular_balanco_calorico(
    treinos: list[Treino], refeicoes: list[Refeicao]
) -> dict[str, float]:
    """Cruza ingestão calórica das refeições com gasto calórico dos treinos."""
    ingestao = sum(ref.calorias_kcal for ref in refeicoes)
    gasto_planejado = sum(t.gasto_calorico_kcal for t in treinos)
    gasto_concluido = sum(
        t.gasto_calorico_kcal for t in treinos if t.concluido
    )
    proteinas = sum(ref.proteinas_g for ref in refeicoes)
    carboidratos = sum(ref.carboidratos_g for ref in refeicoes)
    gorduras = sum(ref.gorduras_g for ref in refeicoes)

    return {
        "ingestao_calorica_kcal": round(ingestao, 2),
        "gasto_calorico_kcal": round(gasto_planejado, 2),
        "gasto_calorico_concluido_kcal": round(gasto_concluido, 2),
        "balanco_calorico_kcal": round(ingestao - gasto_concluido, 2),
        "proteinas_g": round(proteinas, 2),
        "carboidratos_g": round(carboidratos, 2),
        "gorduras_g": round(gorduras, 2),
    }


class RotinaServico:
    """Serviço responsável por treinos, diário alimentar, painel único e alertas."""

    def __init__(
        self,
        repositorio: RotinaRepositorio,
        leitor_agendamentos: LeitorAgendamentos | None = None,
    ) -> None:
        self.repositorio = repositorio
        self.leitor_agendamentos = leitor_agendamentos

    def _buscar_treino_do_usuario(
        self, treino_id: int, usuario_id: int
    ) -> Treino:
        treino = self.repositorio.buscar_treino_por_id(treino_id)
        if not treino:
            raise ErroNaoEncontrado("Treino não encontrado.")
        if treino.usuario_id != usuario_id:
            raise ErroProibido(
                "Você não tem permissão para acessar este treino."
            )
        return treino

    def _buscar_refeicao_do_usuario(
        self, refeicao_id: int, usuario_id: int
    ) -> Refeicao:
        refeicao = self.repositorio.buscar_refeicao_por_id(refeicao_id)
        if not refeicao:
            raise ErroNaoEncontrado("Refeição não encontrada.")
        if refeicao.usuario_id != usuario_id:
            raise ErroProibido(
                "Você não tem permissão para acessar esta refeição."
            )
        return refeicao

    def criar_treino(
        self, usuario_id: int, dados: TreinoCadastro
    ) -> dict[str, Any]:
        treino = Treino(
            id_treino=None,
            usuario_id=usuario_id,
            titulo=dados.titulo,
            descricao=dados.descricao,
            data_treino=dados.data_treino,
            carga_kg=dados.carga_kg,
            gasto_calorico_kcal=dados.gasto_calorico_kcal,
            concluido=False,
        )
        salvo = self.repositorio.criar_treino(treino)
        return _serializar_treino(salvo)

    def listar_treinos(
        self, usuario_id: int, data_treino: str | None = None
    ) -> list[dict[str, Any]]:
        treinos = self.repositorio.listar_treinos(usuario_id, data_treino)
        return [_serializar_treino(t) for t in treinos]

    def atualizar_treino(
        self, treino_id: int, usuario_id: int, dados: TreinoAtualizacao
    ) -> dict[str, Any]:
        self._buscar_treino_do_usuario(treino_id, usuario_id)
        campos = dados.model_dump(exclude_unset=True)
        atualizado = self.repositorio.atualizar_treino(treino_id, campos)
        assert atualizado is not None
        return _serializar_treino(atualizado)

    def concluir_treino(
        self, treino_id: int, usuario_id: int, concluido: bool = True
    ) -> dict[str, Any]:
        self._buscar_treino_do_usuario(treino_id, usuario_id)
        atualizado = self.repositorio.atualizar_treino(
            treino_id, {"concluido": concluido}
        )
        assert atualizado is not None
        return _serializar_treino(atualizado)

    def excluir_treino(self, treino_id: int, usuario_id: int) -> None:
        self._buscar_treino_do_usuario(treino_id, usuario_id)
        self.repositorio.excluir_treino(treino_id)

    def criar_refeicao(
        self, usuario_id: int, dados: RefeicaoCadastro
    ) -> dict[str, Any]:
        refeicao = Refeicao(
            id_refeicao=None,
            usuario_id=usuario_id,
            nome=dados.nome,
            tipo_refeicao=dados.tipo_refeicao,
            data_refeicao=dados.data_refeicao,
            calorias_kcal=dados.calorias_kcal,
            proteinas_g=dados.proteinas_g,
            carboidratos_g=dados.carboidratos_g,
            gorduras_g=dados.gorduras_g,
        )
        salva = self.repositorio.criar_refeicao(refeicao)
        return _serializar_refeicao(salva)

    def listar_refeicoes(
        self, usuario_id: int, data_refeicao: str | None = None
    ) -> list[dict[str, Any]]:
        refeicoes = self.repositorio.listar_refeicoes(
            usuario_id, data_refeicao
        )
        return [_serializar_refeicao(r) for r in refeicoes]

    def atualizar_refeicao(
        self, refeicao_id: int, usuario_id: int, dados: RefeicaoAtualizacao
    ) -> dict[str, Any]:
        self._buscar_refeicao_do_usuario(refeicao_id, usuario_id)
        campos = dados.model_dump(exclude_unset=True)
        atualizada = self.repositorio.atualizar_refeicao(refeicao_id, campos)
        assert atualizada is not None
        return _serializar_refeicao(atualizada)

    def excluir_refeicao(self, refeicao_id: int, usuario_id: int) -> None:
        self._buscar_refeicao_do_usuario(refeicao_id, usuario_id)
        self.repositorio.excluir_refeicao(refeicao_id)

    def _carregar_agendamentos_dia(
        self,
        usuario_id: int,
        data_texto: str,
        agendamentos_dia: list[dict[str, Any]] | None,
    ) -> list[dict[str, Any]]:
        if agendamentos_dia is not None:
            return agendamentos_dia
        if self.leitor_agendamentos is None:
            return []
        itens = self.leitor_agendamentos.listar_por_usuario(
            usuario_id, prefixo_data=data_texto
        )
        return [serializar_agendamento(item) for item in itens]

    def _montar_alertas(
        self,
        data_texto: str,
        treinos: list[Treino],
        refeicoes: list[Refeicao],
        resumo_calorico: dict[str, float],
        agendamentos: list[dict[str, Any]],
    ) -> list[dict[str, str]]:
        alertas: list[Alerta] = []

        pendentes = [t for t in treinos if not t.concluido]
        if pendentes:
            titulos = ", ".join(t.titulo for t in pendentes)
            alertas.append(
                Alerta(
                    tipo="treino_pendente",
                    prioridade="alta",
                    mensagem=(
                        f"Você possui {len(pendentes)} treino(s) pendente(s) "
                        f"para {data_texto}: {titulos}."
                    ),
                )
            )

        if not refeicoes:
            alertas.append(
                Alerta(
                    tipo="diario_alimentar_vazio",
                    prioridade="media",
                    mensagem=(
                        f"Nenhuma refeição registrada para {data_texto}. "
                        "Atualize seu diário alimentar."
                    ),
                )
            )

        if resumo_calorico["balanco_calorico_kcal"] > 1000:
            alertas.append(
                Alerta(
                    tipo="superavit_calorico_elevado",
                    prioridade="media",
                    mensagem=(
                        f"Balanço calórico elevado em {data_texto} "
                        f"({resumo_calorico['balanco_calorico_kcal']} kcal)."
                    ),
                )
            )

        for ag in agendamentos:
            if ag["status"] == "Confirmado":
                alertas.append(
                    Alerta(
                        tipo="agendamento_confirmado",
                        prioridade="alta",
                        mensagem=(
                            f"Compromisso confirmado com profissional #{ag['profissional_id']} "
                            f"em {ag['data_hora']}."
                        ),
                    )
                )
            elif ag["status"] == "Pendente":
                alertas.append(
                    Alerta(
                        tipo="agendamento_pendente",
                        prioridade="baixa",
                        mensagem=(
                            f"Agendamento #{ag['id']} para {ag['data_hora']} "
                            "aguardando confirmação do profissional."
                        ),
                    )
                )

        return [_serializar_alerta(a) for a in alertas]

    def gerar_alertas_diarios(
        self,
        usuario_id: int,
        data_texto: str,
        agendamentos_dia: list[dict[str, Any]] | None = None,
    ) -> list[dict[str, str]]:
        treinos = self.repositorio.listar_treinos(usuario_id, data_texto)
        refeicoes = self.repositorio.listar_refeicoes(usuario_id, data_texto)
        resumo = calcular_balanco_calorico(treinos, refeicoes)
        agendamentos = self._carregar_agendamentos_dia(
            usuario_id, data_texto, agendamentos_dia
        )
        return self._montar_alertas(
            data_texto, treinos, refeicoes, resumo, agendamentos
        )

    def obter_painel_diario(
        self,
        usuario_id: int,
        data_texto: str,
        agendamentos_dia: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        treinos = self.repositorio.listar_treinos(usuario_id, data_texto)
        refeicoes = self.repositorio.listar_refeicoes(usuario_id, data_texto)
        resumo = calcular_balanco_calorico(treinos, refeicoes)
        agendamentos = self._carregar_agendamentos_dia(
            usuario_id, data_texto, agendamentos_dia
        )
        alertas = self._montar_alertas(
            data_texto, treinos, refeicoes, resumo, agendamentos
        )

        return {
            "data": data_texto,
            "resumo_calorico": resumo,
            "treinos": [_serializar_treino(t) for t in treinos],
            "refeicoes": [_serializar_refeicao(r) for r in refeicoes],
            "agendamentos": agendamentos,
            "alertas": alertas,
        }
