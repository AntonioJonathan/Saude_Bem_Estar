"""Ponto de entrada da API REST do Sistema Integrado de Saúde e Bem-Estar."""

import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

if __package__ in (None, ""):
    _diretorio_raiz = str(Path(__file__).resolve().parent.parent)
    if _diretorio_raiz not in sys.path:
        sys.path.insert(0, _diretorio_raiz)

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from aplicacao.modulos.autenticacao.controlador import (
    roteador as roteador_autenticacao,
)
from aplicacao.modulos.profissional.controlador import (
    roteador as roteador_profissional,
)
from aplicacao.modulos.rotina.controlador import roteador as roteador_rotina
from aplicacao.nucleo.banco_dados import inicializar_banco
from aplicacao.nucleo.configuracao import CAMINHO_BANCO_PADRAO
from aplicacao.nucleo.excecoes import ErroDominio


def criar_aplicacao(caminho_banco: str | None = None) -> FastAPI:
    """Fábrica do Monólito Modular FastAPI com isolamento de banco de dados."""
    caminho_resolvido = caminho_banco or CAMINHO_BANCO_PADRAO

    @asynccontextmanager
    async def ciclo_vida(servidor: FastAPI) -> AsyncIterator[None]:
        inicializar_banco(servidor.state.caminho_banco)
        yield

    servidor = FastAPI(
        title="Sistema Integrado de Saúde e Bem-Estar — API",
        description=(
            "Back-end em Monólito Modular (Cliente-Servidor) para gestão "
            "unificada de treinos, diário alimentar, painel único, alertas "
            "organizacionais e agendamento com profissionais de saúde."
        ),
        version="1.0.0",
        lifespan=ciclo_vida,
    )
    servidor.state.caminho_banco = caminho_resolvido

    @servidor.exception_handler(ErroDominio)
    async def tratar_erro_dominio(
        _requisicao: Request, erro: ErroDominio
    ) -> JSONResponse:
        return JSONResponse(
            status_code=erro.codigo_status,
            content={"erro": erro.mensagem},
        )

    @servidor.exception_handler(RequestValidationError)
    async def tratar_erro_validacao(
        _requisicao: Request, erro: RequestValidationError
    ) -> JSONResponse:
        detalhes = [
            {
                "campo": ".".join(str(loc) for loc in item["loc"]),
                "mensagem": item["msg"],
            }
            for item in erro.errors()
        ]
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={
                "erro": "Dados de entrada inválidos.",
                "detalhes": detalhes,
            },
        )

    @servidor.get("/status", tags=["Sistema"])
    def verificar_status() -> dict[str, str]:
        """Verifica se o servidor da API está ativo."""
        return {
            "status": "ativo",
            "servico": "Sistema Integrado de Saúde e Bem-Estar",
        }

    servidor.include_router(roteador_autenticacao)
    servidor.include_router(roteador_rotina)
    servidor.include_router(roteador_profissional)

    return servidor


aplicacao = criar_aplicacao()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "aplicacao.principal:aplicacao",
        host="127.0.0.1",
        port=8000,
        reload=True,
    )
