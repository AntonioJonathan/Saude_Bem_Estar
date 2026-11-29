"""Camada Controlador (rotas REST) do módulo de Integração Profissional."""

from typing import Any

from fastapi import APIRouter, Depends, status

from aplicacao.modulos.profissional.modelos import AgendamentoSolicitacao
from aplicacao.modulos.profissional.repositorio import AgendamentoRepositorio
from aplicacao.modulos.profissional.servico import AgendamentoServico
from aplicacao.nucleo.banco_dados import obter_caminho_banco
from aplicacao.nucleo.seguranca import (
    exigir_profissional,
    exigir_usuario,
    obter_ator_autenticado,
)


roteador = APIRouter(tags=["Integração Profissional"])


def _obter_servico(
    caminho_banco: str = Depends(obter_caminho_banco),
) -> AgendamentoServico:
    return AgendamentoServico(AgendamentoRepositorio(caminho_banco))


@roteador.post("/agendamentos", status_code=status.HTTP_201_CREATED)
def solicitar_agendamento(
    dados: AgendamentoSolicitacao,
    ator: dict[str, Any] = Depends(exigir_usuario),
    servico: AgendamentoServico = Depends(_obter_servico),
) -> dict[str, Any]:
    """Solicita um agendamento com profissional de saúde verificando disponibilidade."""
    return servico.solicitar_agendamento(ator["id"], dados)


@roteador.get("/agendamentos")
def listar_agendamentos(
    ator: dict[str, Any] = Depends(obter_ator_autenticado),
    servico: AgendamentoServico = Depends(_obter_servico),
) -> list[dict[str, Any]]:
    """Lista os agendamentos vinculados ao usuário ou profissional autenticado."""
    return servico.listar_agendamentos(ator)


@roteador.get("/agendamentos/{agendamento_id}")
def obter_agendamento(
    agendamento_id: int,
    ator: dict[str, Any] = Depends(obter_ator_autenticado),
    servico: AgendamentoServico = Depends(_obter_servico),
) -> dict[str, Any]:
    """Consulta detalhes de um agendamento específico com controle de acesso."""
    return servico.obter_agendamento(agendamento_id, ator)


@roteador.patch("/agendamentos/{agendamento_id}/confirmar")
def confirmar_agendamento(
    agendamento_id: int,
    ator: dict[str, Any] = Depends(exigir_profissional),
    servico: AgendamentoServico = Depends(_obter_servico),
) -> dict[str, Any]:
    """Permite ao profissional responsável confirmar um agendamento pendente."""
    return servico.confirmar_agendamento(agendamento_id, ator["id"])


@roteador.patch("/agendamentos/{agendamento_id}/cancelar")
def cancelar_agendamento(
    agendamento_id: int,
    ator: dict[str, Any] = Depends(obter_ator_autenticado),
    servico: AgendamentoServico = Depends(_obter_servico),
) -> dict[str, Any]:
    """Cancela um agendamento pelo usuário solicitante ou profissional vinculado."""
    return servico.cancelar_agendamento(agendamento_id, ator)


@roteador.get("/notificacoes")
def listar_notificacoes(
    ator: dict[str, Any] = Depends(exigir_profissional),
    servico: AgendamentoServico = Depends(_obter_servico),
) -> list[dict[str, Any]]:
    """Lista as notificações de novos agendamentos do profissional autenticado."""
    return servico.listar_notificacoes(ator["id"])