"""Camada Serviço do módulo de Autenticação e Perfis."""

from typing import Any

from aplicacao.modulos.autenticacao.modelos import (
    LoginEntrada,
    Profissional,
    ProfissionalCadastro,
    Usuario,
    UsuarioAtualizacao,
    UsuarioCadastro,
)
from aplicacao.modulos.autenticacao.repositorio import AutenticacaoRepositorio
from aplicacao.nucleo.excecoes import (
    ErroConflito,
    ErroNaoAutorizado,
    ErroNaoEncontrado,
)
from aplicacao.nucleo.seguranca import criar_token_acesso, gerar_hash_senha


def _serializar_usuario(usuario: Usuario) -> dict[str, Any]:
    return {
        "id": usuario.id_usuario,
        "nome": usuario.nome,
        "email": usuario.email,
        "peso_kg": usuario.peso_kg,
        "altura_cm": usuario.altura_cm,
        "objetivo": usuario.objetivo,
        "criado_em": usuario.criado_em,
        "tipo_perfil": "usuario",
    }


def _serializar_profissional(profissional: Profissional) -> dict[str, Any]:
    return {
        "id": profissional.id_profissional,
        "nome": profissional.nome,
        "email": profissional.email,
        "registro_profissional": profissional.registro_profissional,
        "especialidade": profissional.especialidade,
        "criado_em": profissional.criado_em,
        "tipo_perfil": "profissional",
    }


class AutenticacaoServico:
    """Serviço responsável por cadastro, autenticação e gestão de perfis."""

    def __init__(self, repositorio: AutenticacaoRepositorio) -> None:
        self.repositorio = repositorio

    def _garantir_email_disponivel(self, email: str) -> None:
        if self.repositorio.buscar_usuario_por_email(
            email
        ) or self.repositorio.buscar_profissional_por_email(email):
            raise ErroConflito("E-mail já cadastrado no sistema.")

    def cadastrar_usuario(self, dados: UsuarioCadastro) -> dict[str, Any]:
        self._garantir_email_disponivel(dados.email)
        usuario = Usuario(
            id_usuario=None,
            nome=dados.nome,
            email=dados.email,
            senha_hash=gerar_hash_senha(dados.senha),
            peso_kg=dados.peso_kg,
            altura_cm=dados.altura_cm,
            objetivo=dados.objetivo,
        )
        salvo = self.repositorio.criar_usuario(usuario)
        return _serializar_usuario(salvo)

    def cadastrar_profissional(
        self, dados: ProfissionalCadastro
    ) -> dict[str, Any]:
        self._garantir_email_disponivel(dados.email)
        if self.repositorio.buscar_profissional_por_registro(
            dados.registro_profissional
        ):
            raise ErroConflito("Registro profissional já cadastrado.")

        profissional = Profissional(
            id_profissional=None,
            nome=dados.nome,
            email=dados.email,
            senha_hash=gerar_hash_senha(dados.senha),
            registro_profissional=dados.registro_profissional,
            especialidade=dados.especialidade,
        )
        salvo = self.repositorio.criar_profissional(profissional)
        return _serializar_profissional(salvo)

    def autenticar(self, dados: LoginEntrada) -> dict[str, Any]:
        usuario = self.repositorio.buscar_usuario_por_email(dados.email)
        if usuario and usuario.autenticar(dados.senha):
            assert usuario.id_usuario is not None
            token = criar_token_acesso(
                id_ator=usuario.id_usuario,
                tipo_perfil="usuario",
                email=usuario.email,
            )
            return {
                "token_acesso": token,
                "tipo_token": "bearer",
                "tipo_perfil": "usuario",
                "perfil": _serializar_usuario(usuario),
            }

        profissional = self.repositorio.buscar_profissional_por_email(
            dados.email
        )
        if profissional and profissional.autenticar(dados.senha):
            assert profissional.id_profissional is not None
            token = criar_token_acesso(
                id_ator=profissional.id_profissional,
                tipo_perfil="profissional",
                email=profissional.email,
            )
            return {
                "token_acesso": token,
                "tipo_token": "bearer",
                "tipo_perfil": "profissional",
                "perfil": _serializar_profissional(profissional),
            }

        raise ErroNaoAutorizado("E-mail ou senha inválidos.")

    def obter_perfil(self, ator: dict[str, Any]) -> dict[str, Any]:
        if ator["tipo_perfil"] == "usuario":
            usuario = self.repositorio.buscar_usuario_por_id(ator["id"])
            if not usuario:
                raise ErroNaoEncontrado("Usuário não encontrado.")
            return _serializar_usuario(usuario)

        profissional = self.repositorio.buscar_profissional_por_id(ator["id"])
        if not profissional:
            raise ErroNaoEncontrado("Profissional não encontrado.")
        return _serializar_profissional(profissional)

    def atualizar_perfil_usuario(
        self, usuario_id: int, dados: UsuarioAtualizacao
    ) -> dict[str, Any]:
        campos = dados.model_dump(exclude_unset=True)
        atualizado = self.repositorio.atualizar_usuario(usuario_id, campos)
        if not atualizado:
            raise ErroNaoEncontrado("Usuário não encontrado.")
        return _serializar_usuario(atualizado)

    def listar_profissionais(self) -> list[dict[str, Any]]:
        return [
            _serializar_profissional(prof)
            for prof in self.repositorio.listar_profissionais()
        ]
