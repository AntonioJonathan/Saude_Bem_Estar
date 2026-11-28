"""Camada Controlador (rotas REST) do módulo de Autenticação e Perfis."""

from typing import Any

from fastapi import APIRouter, Depends, status

from aplicacao.modulos.autenticacao.modelos import (
    LoginEntrada,
    ProfissionalCadastro,
    UsuarioAtualizacao,
    UsuarioCadastro,
)
from aplicacao.modulos.autenticacao.repositorio import AutenticacaoRepositorio
from aplicacao.modulos.autenticacao.servico import AutenticacaoServico
from aplicacao.nucleo.banco_dados import obter_caminho_banco
from aplicacao.nucleo.seguranca import exigir_usuario, obter_ator_autenticado


roteador = APIRouter(prefix="/autenticacao", tags=["Autenticação e Perfis"])


def _obter_servico(
    caminho_banco: str = Depends(obter_caminho_banco),
) -> AutenticacaoServico:
    return AutenticacaoServico(AutenticacaoRepositorio(caminho_banco))


@roteador.post("/usuarios", status_code=status.HTTP_201_CREATED)
def cadastrar_usuario(
    dados: UsuarioCadastro,
    servico: AutenticacaoServico = Depends(_obter_servico),
) -> dict[str, Any]:
    """Cadastra um novo usuário comum (aluno) com senha protegida por hash."""
    return servico.cadastrar_usuario(dados)


@roteador.post("/profissionais", status_code=status.HTTP_201_CREATED)
def cadastrar_profissional(
    dados: ProfissionalCadastro,
    servico: AutenticacaoServico = Depends(_obter_servico),
) -> dict[str, Any]:
    """Cadastra um novo profissional de saúde (nutricionista ou educador físico)."""
    return servico.cadastrar_profissional(dados)


@roteador.post("/login")
def login(
    dados: LoginEntrada,
    servico: AutenticacaoServico = Depends(_obter_servico),
) -> dict[str, Any]:
    """Autentica usuário ou profissional e retorna um token JWT Bearer."""
    return servico.autenticar(dados)


@roteador.get("/eu")
def obter_meu_perfil(
    ator: dict[str, Any] = Depends(obter_ator_autenticado),
    servico: AutenticacaoServico = Depends(_obter_servico),
) -> dict[str, Any]:
    """Retorna os dados do perfil autenticado (sem expor hash de senha)."""
    return servico.obter_perfil(ator)


@roteador.put("/eu")
def atualizar_meu_perfil(
    dados: UsuarioAtualizacao,
    ator: dict[str, Any] = Depends(exigir_usuario),
    servico: AutenticacaoServico = Depends(_obter_servico),
) -> dict[str, Any]:
    """Atualiza dados biométricos e objetivo do usuário comum autenticado."""
    return servico.atualizar_perfil_usuario(ator["id"], dados)


@roteador.get("/profissionais")
def listar_profissionais(
    servico: AutenticacaoServico = Depends(_obter_servico),
) -> list[dict[str, Any]]:
    """Lista profissionais de saúde disponíveis para atendimento e agendamento."""
    return servico.listar_profissionais()
