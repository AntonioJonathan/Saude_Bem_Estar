"""Camada Serviço do módulo de Integração Profissional."""

from typing import Any

from aplicacao.modulos.profissional.modelos import (
    STATUS_CANCELADO,
    STATUS_CONFIRMADO,
    Agendamento,
    AgendamentoSolicitacao,
    Notificacao,
)
from aplicacao.modulos.profissional.repositorio import AgendamentoRepositorio
from aplicacao.nucleo.excecoes import (
    ErroConflito,
    ErroNaoEncontrado,
    ErroProibido,
)


def serializar_agendamento(agendamento: Agendamento) -> dict[str, Any]:
    """Converte entidade Agendamento em dicionário de resposta JSON."""
    return {
        "id": agendamento.id_agendamento,
        "usuario_id": agendamento.usuario_id,
        "profissional_id": agendamento.profissional_id,
        "data_hora": agendamento.data_hora,
        "status": agendamento.status,
        "observacao": agendamento.observacao,
        "criado_em": agendamento.criado_em,
    }


def _serializar_notificacao(notificacao: Notificacao) -> dict[str, Any]:
    return {
        "id": notificacao.id_notificacao,
        "profissional_id": notificacao.profissional_id,
        "agendamento_id": notificacao.agendamento_id,
        "mensagem": notificacao.mensagem,
        "lida": notificacao.lida,
        "criado_em": notificacao.criado_em,
    }


class AgendamentoServico:
    """Orquestra o fluxo de agendamento e notificações conforme Diagrama de Sequência."""

    def __init__(self, repositorio: AgendamentoRepositorio) -> None:
        self.repositorio = repositorio

    def solicitar_agendamento(
        self, usuario_id: int, dados: AgendamentoSolicitacao
    ) -> dict[str, Any]:
        """Executa solicitarAgendamento -> verificarDisponibilidade -> salvar -> notificar."""
        novo_agendamento = Agendamento.criar_agendamento(
            usuario_id=usuario_id,
            profissional_id=dados.profissional_id,
            data_hora=dados.data_hora,
            observacao=dados.observacao,
        )

        if not self.repositorio.profissional_existe(dados.profissional_id):
            raise ErroNaoEncontrado("Profissional não encontrado.")

        if not self.repositorio.verificar_disponibilidade(
            dados.profissional_id, dados.data_hora
        ):
            raise ErroConflito(
                "Horário indisponível para o profissional selecionado."
            )

        salvo = self.repositorio.salvar(novo_agendamento)
        self.notificar_nova_solicitacao(salvo)

        return {
            "agendamento": serializar_agendamento(salvo),
            "mensagem": "Aguardando Confirmação",
        }

    def notificar_nova_solicitacao(
        self, agendamento: Agendamento
    ) -> Notificacao:
        assert agendamento.id_agendamento is not None
        notificacao = Notificacao(
            id_notificacao=None,
            profissional_id=agendamento.profissional_id,
            agendamento_id=agendamento.id_agendamento,
            mensagem=(
                f"Nova solicitação de agendamento #{agendamento.id_agendamento} "
                f"para {agendamento.data_hora}."
            ),
        )
        return self.repositorio.salvar_notificacao(notificacao)

    def _buscar_com_permissao(
        self, agendamento_id: int, ator: dict[str, Any]
    ) -> Agendamento:
        agendamento = self.repositorio.buscar_por_id(agendamento_id)
        if not agendamento:
            raise ErroNaoEncontrado("Agendamento não encontrado.")

        eh_dono = (
            ator["tipo_perfil"] == "usuario"
            and agendamento.usuario_id == ator["id"]
        )
        eh_profissional = (
            ator["tipo_perfil"] == "profissional"
            and agendamento.profissional_id == ator["id"]
        )
        if not (eh_dono or eh_profissional):
            raise ErroProibido(
                "Você não tem permissão para acessar este agendamento."
            )
        return agendamento

    def confirmar_agendamento(
        self, agendamento_id: int, profissional_id: int
    ) -> dict[str, Any]:
        agendamento = self.repositorio.buscar_por_id(agendamento_id)
        if not agendamento:
            raise ErroNaoEncontrado("Agendamento não encontrado.")
        if agendamento.profissional_id != profissional_id:
            raise ErroProibido(
                "Apenas o profissional responsável pode confirmar este agendamento."
            )

        agendamento.atualizar_status(STATUS_CONFIRMADO)
        atualizado = self.repositorio.atualizar_status(
            agendamento_id, agendamento.status
        )
        assert atualizado is not None
        return serializar_agendamento(atualizado)

    def cancelar_agendamento(
        self, agendamento_id: int, ator: dict[str, Any]
    ) -> dict[str, Any]:
        agendamento = self._buscar_com_permissao(agendamento_id, ator)
        agendamento.atualizar_status(STATUS_CANCELADO)
        atualizado = self.repositorio.atualizar_status(
            agendamento_id, agendamento.status
        )
        assert atualizado is not None
        return serializar_agendamento(atualizado)

    def listar_agendamentos(
        self, ator: dict[str, Any]
    ) -> list[dict[str, Any]]:
        if ator["tipo_perfil"] == "usuario":
            itens = self.repositorio.listar_por_usuario(ator["id"])
        else:
            itens = self.repositorio.listar_por_profissional(ator["id"])
        return [serializar_agendamento(item) for item in itens]

    def obter_agendamento(
        self, agendamento_id: int, ator: dict[str, Any]
    ) -> dict[str, Any]:
        agendamento = self._buscar_com_permissao(agendamento_id, ator)
        return serializar_agendamento(agendamento)

    def listar_notificacoes(
        self, profissional_id: int
    ) -> list[dict[str, Any]]:
        notificacoes = self.repositorio.listar_notificacoes_profissional(
            profissional_id
        )
        return [_serializar_notificacao(item) for item in notificacoes]