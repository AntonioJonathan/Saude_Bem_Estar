"""Camada Controlador (rotas REST) do módulo de Automação e Rotina."""

from datetime import date
from typing import Any

from fastapi import APIRouter, Body, Depends, Query, Response, status

from aplicacao.modulos.profissional.repositorio import AgendamentoRepositorio
from aplicacao.modulos.rotina.modelos import (
    RefeicaoAtualizacao,
    RefeicaoCadastro,
    TreinoAtualizacao,
    TreinoCadastro,
    TreinoConclusao,
    validar_data_iso,
)
from aplicacao.modulos.rotina.repositorio import RotinaRepositorio
from aplicacao.modulos.rotina.servico import RotinaServico
from aplicacao.nucleo.banco_dados import obter_caminho_banco
from aplicacao.nucleo.excecoes import ErroValidacao
from aplicacao.nucleo.seguranca import exigir_usuario


roteador = APIRouter()


def _obter_servico(
    caminho_banco: str = Depends(obter_caminho_banco),
) -> RotinaServico:
    return RotinaServico(
        repositorio=RotinaRepositorio(caminho_banco),
        leitor_agendamentos=AgendamentoRepositorio(caminho_banco),
    )


def _interpretar_data_opcional(parametro_data: str | None) -> str | None:
    if parametro_data is None:
        return None
    try:
        return validar_data_iso(parametro_data)
    except ValueError as exc:
        raise ErroValidacao(str(exc)) from exc


def _resolver_data_alvo(parametro_data: str | None) -> str:
    if parametro_data is None:
        return date.today().isoformat()
    convertida = _interpretar_data_opcional(parametro_data)
    assert convertida is not None
    return convertida


@roteador.post(
    "/treinos",
    status_code=status.HTTP_201_CREATED,
    tags=["Treinos"],
)
def criar_treino(
    dados: TreinoCadastro,
    ator: dict[str, Any] = Depends(exigir_usuario),
    servico: RotinaServico = Depends(_obter_servico),
) -> dict[str, Any]:
    """Registra um novo treino na rotina do usuário."""
    return servico.criar_treino(ator["id"], dados)


@roteador.get("/treinos", tags=["Treinos"])
def listar_treinos(
    data: str | None = Query(
        default=None, description="Filtrar por AAAA-MM-DD"
    ),
    ator: dict[str, Any] = Depends(exigir_usuario),
    servico: RotinaServico = Depends(_obter_servico),
) -> list[dict[str, Any]]:
    """Lista treinos do usuário autenticado, opcionalmente filtrados por data."""
    return servico.listar_treinos(
        ator["id"], _interpretar_data_opcional(data)
    )


@roteador.put("/treinos/{treino_id}", tags=["Treinos"])
def atualizar_treino(
    treino_id: int,
    dados: TreinoAtualizacao,
    ator: dict[str, Any] = Depends(exigir_usuario),
    servico: RotinaServico = Depends(_obter_servico),
) -> dict[str, Any]:
    """Atualiza carga, calorias ou descrição de um treino do usuário."""
    return servico.atualizar_treino(treino_id, ator["id"], dados)


@roteador.patch("/treinos/{treino_id}/concluir", tags=["Treinos"])
def concluir_treino(
    treino_id: int,
    dados: TreinoConclusao | None = Body(default=None),
    ator: dict[str, Any] = Depends(exigir_usuario),
    servico: RotinaServico = Depends(_obter_servico),
) -> dict[str, Any]:
    """Marca um treino como concluído (ou reabre se concluido=false)."""
    concluido = True if dados is None else dados.concluido
    return servico.concluir_treino(treino_id, ator["id"], concluido)


@roteador.delete(
    "/treinos/{treino_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Treinos"],
)
def excluir_treino(
    treino_id: int,
    ator: dict[str, Any] = Depends(exigir_usuario),
    servico: RotinaServico = Depends(_obter_servico),
) -> Response:
    """Remove um treino pertencente ao usuário autenticado."""
    servico.excluir_treino(treino_id, ator["id"])
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@roteador.post(
    "/refeicoes",
    status_code=status.HTTP_201_CREATED,
    tags=["Diário Alimentar"],
)
def criar_refeicao(
    dados: RefeicaoCadastro,
    ator: dict[str, Any] = Depends(exigir_usuario),
    servico: RotinaServico = Depends(_obter_servico),
) -> dict[str, Any]:
    """Registra uma refeição no diário alimentar do usuário."""
    return servico.criar_refeicao(ator["id"], dados)


@roteador.get("/refeicoes", tags=["Diário Alimentar"])
def listar_refeicoes(
    data: str | None = Query(
        default=None, description="Filtrar por AAAA-MM-DD"
    ),
    ator: dict[str, Any] = Depends(exigir_usuario),
    servico: RotinaServico = Depends(_obter_servico),
) -> list[dict[str, Any]]:
    """Lista refeições do usuário autenticado, opcionalmente filtradas por data."""
    return servico.listar_refeicoes(
        ator["id"], _interpretar_data_opcional(data)
    )


@roteador.put("/refeicoes/{refeicao_id}", tags=["Diário Alimentar"])
def atualizar_refeicao(
    refeicao_id: int,
    dados: RefeicaoAtualizacao,
    ator: dict[str, Any] = Depends(exigir_usuario),
    servico: RotinaServico = Depends(_obter_servico),
) -> dict[str, Any]:
    """Atualiza uma refeição registrada no diário alimentar."""
    return servico.atualizar_refeicao(refeicao_id, ator["id"], dados)


@roteador.delete(
    "/refeicoes/{refeicao_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Diário Alimentar"],
)
def excluir_refeicao(
    refeicao_id: int,
    ator: dict[str, Any] = Depends(exigir_usuario),
    servico: RotinaServico = Depends(_obter_servico),
) -> Response:
    """Remove uma refeição pertencente ao usuário autenticado."""
    servico.excluir_refeicao(refeicao_id, ator["id"])
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@roteador.get("/painel", tags=["Painel Único e Automação"])
def obter_painel_diario(
    data: str | None = Query(
        default=None, description="Data AAAA-MM-DD (padrão: hoje)"
    ),
    ator: dict[str, Any] = Depends(exigir_usuario),
    servico: RotinaServico = Depends(_obter_servico),
) -> dict[str, Any]:
    """Unifica treinos, refeições, compromissos, balanço calórico e alertas do dia."""
    return servico.obter_painel_diario(ator["id"], _resolver_data_alvo(data))


@roteador.get("/alertas", tags=["Painel Único e Automação"])
def listar_alertas_diarios(
    data: str | None = Query(
        default=None, description="Data AAAA-MM-DD (padrão: hoje)"
    ),
    ator: dict[str, Any] = Depends(exigir_usuario),
    servico: RotinaServico = Depends(_obter_servico),
) -> list[dict[str, str]]:
    """Retorna alertas organizacionais automáticos para a data informada."""
    return servico.gerar_alertas_diarios(
        ator["id"], _resolver_data_alvo(data)
    )
