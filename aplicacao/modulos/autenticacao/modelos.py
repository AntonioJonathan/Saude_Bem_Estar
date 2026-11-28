"""Entidades de domínio e esquemas de entrada do módulo de Autenticação e Perfis."""

import re
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, Field, field_validator

from aplicacao.nucleo.seguranca import verificar_senha


_PADRAO_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validar_email(valor: str) -> str:
    limpo = valor.strip().lower()
    if not _PADRAO_EMAIL.match(limpo):
        raise ValueError("Formato de e-mail inválido.")
    return limpo


@dataclass
class Usuario:
    """Entidade de domínio para o usuário final (aluno)."""

    id_usuario: int | None
    nome: str
    email: str
    senha_hash: str
    peso_kg: float | None = None
    altura_cm: float | None = None
    objetivo: str | None = None
    criado_em: str = ""

    def autenticar(self, senha: str) -> bool:
        """Valida a senha informada contra o hash armazenado."""
        return verificar_senha(senha, self.senha_hash)

    def solicitar_agendamento_dados(
        self, id_profissional: int, data_hora: str
    ) -> dict[str, Any]:
        """Prepara os dados necessários para solicitar um agendamento."""
        return {
            "usuario_id": self.id_usuario,
            "profissional_id": id_profissional,
            "data_hora": data_hora,
        }


@dataclass
class Profissional:
    """Entidade de domínio para profissionais de saúde."""

    id_profissional: int | None
    nome: str
    email: str
    senha_hash: str
    registro_profissional: str
    especialidade: str
    criado_em: str = ""

    def autenticar(self, senha: str) -> bool:
        """Valida a senha informada contra o hash armazenado."""
        return verificar_senha(senha, self.senha_hash)

    def confirmar_agendamento(self, agendamento: Any) -> Any:
        """Confirma um agendamento atribuído ao profissional."""
        agendamento.atualizar_status("Confirmado")
        return agendamento


class UsuarioCadastro(BaseModel):
    """Esquema para cadastro de usuário comum."""

    nome: str = Field(..., min_length=2, max_length=120)
    email: str
    senha: str = Field(..., min_length=6, max_length=128)
    peso_kg: float | None = Field(default=None, ge=20, le=350)
    altura_cm: float | None = Field(default=None, ge=50, le=250)
    objetivo: str | None = Field(default=None, max_length=200)

    @field_validator("nome")
    @classmethod
    def _limpar_nome(cls, valor: str) -> str:
        limpo = valor.strip()
        if len(limpo) < 2:
            raise ValueError("O nome deve ter pelo menos 2 caracteres.")
        return limpo

    @field_validator("email")
    @classmethod
    def _validar_email_campo(cls, valor: str) -> str:
        return _validar_email(valor)


class UsuarioAtualizacao(BaseModel):
    """Esquema para atualização do perfil biométrico e objetivos do usuário."""

    nome: str | None = Field(default=None, min_length=2, max_length=120)
    peso_kg: float | None = Field(default=None, ge=20, le=350)
    altura_cm: float | None = Field(default=None, ge=50, le=250)
    objetivo: str | None = Field(default=None, max_length=200)

    @field_validator("nome")
    @classmethod
    def _limpar_nome(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        limpo = valor.strip()
        if len(limpo) < 2:
            raise ValueError("O nome deve ter pelo menos 2 caracteres.")
        return limpo


class ProfissionalCadastro(BaseModel):
    """Esquema para cadastro de profissional de saúde."""

    nome: str = Field(..., min_length=2, max_length=120)
    email: str
    senha: str = Field(..., min_length=6, max_length=128)
    registro_profissional: str = Field(..., min_length=3, max_length=50)
    especialidade: str = Field(..., min_length=2, max_length=80)

    @field_validator("nome", "registro_profissional", "especialidade")
    @classmethod
    def _limpar_obrigatorios(cls, valor: str) -> str:
        limpo = valor.strip()
        if not limpo:
            raise ValueError("Campo obrigatório não pode ser vazio.")
        return limpo

    @field_validator("email")
    @classmethod
    def _validar_email_campo(cls, valor: str) -> str:
        return _validar_email(valor)


class LoginEntrada(BaseModel):
    """Esquema para autenticação de usuários e profissionais."""

    email: str
    senha: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def _validar_email_campo(cls, valor: str) -> str:
        return _validar_email(valor)
