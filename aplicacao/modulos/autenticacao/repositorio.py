"""Camada Repositório para persistência de usuários e profissionais."""

import sqlite3
from datetime import datetime, timezone
from typing import Any

from aplicacao.modulos.autenticacao.modelos import Profissional, Usuario
from aplicacao.nucleo.banco_dados import escopo_conexao


def _linha_para_usuario(linha: sqlite3.Row) -> Usuario:
    return Usuario(
        id_usuario=int(linha["id"]),
        nome=linha["nome"],
        email=linha["email"],
        senha_hash=linha["senha_hash"],
        peso_kg=linha["peso_kg"],
        altura_cm=linha["altura_cm"],
        objetivo=linha["objetivo"],
        criado_em=linha["criado_em"],
    )


def _linha_para_profissional(linha: sqlite3.Row) -> Profissional:
    return Profissional(
        id_profissional=int(linha["id"]),
        nome=linha["nome"],
        email=linha["email"],
        senha_hash=linha["senha_hash"],
        registro_profissional=linha["registro_profissional"],
        especialidade=linha["especialidade"],
        criado_em=linha["criado_em"],
    )


class AutenticacaoRepositorio:
    """Repositório SQLite para usuários e profissionais."""

    def __init__(self, caminho_banco: str) -> None:
        self.caminho_banco = caminho_banco

    def criar_usuario(self, usuario: Usuario) -> Usuario:
        criado_em = usuario.criado_em or datetime.now(timezone.utc).isoformat()
        with escopo_conexao(self.caminho_banco) as conexao:
            cursor = conexao.execute(
                """
                INSERT INTO usuarios (nome, email, senha_hash, peso_kg, altura_cm, objetivo, criado_em)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    usuario.nome,
                    usuario.email,
                    usuario.senha_hash,
                    usuario.peso_kg,
                    usuario.altura_cm,
                    usuario.objetivo,
                    criado_em,
                ),
            )
            usuario.id_usuario = int(cursor.lastrowid)
            usuario.criado_em = criado_em
        return usuario

    def buscar_usuario_por_email(self, email: str) -> Usuario | None:
        with escopo_conexao(self.caminho_banco) as conexao:
            linha = conexao.execute(
                "SELECT * FROM usuarios WHERE email = ?", (email,)
            ).fetchone()
        return _linha_para_usuario(linha) if linha else None

    def buscar_usuario_por_id(self, usuario_id: int) -> Usuario | None:
        with escopo_conexao(self.caminho_banco) as conexao:
            linha = conexao.execute(
                "SELECT * FROM usuarios WHERE id = ?", (usuario_id,)
            ).fetchone()
        return _linha_para_usuario(linha) if linha else None

    def atualizar_usuario(
        self, usuario_id: int, campos: dict[str, Any]
    ) -> Usuario | None:
        permitidos = {"nome", "peso_kg", "altura_cm", "objetivo"}
        atualizacoes = {k: v for k, v in campos.items() if k in permitidos}
        if not atualizacoes:
            return self.buscar_usuario_por_id(usuario_id)

        clausula_set = ", ".join(f"{col} = ?" for col in atualizacoes)
        valores = list(atualizacoes.values()) + [usuario_id]

        with escopo_conexao(self.caminho_banco) as conexao:
            conexao.execute(
                f"UPDATE usuarios SET {clausula_set} WHERE id = ?",
                valores,
            )
            linha = conexao.execute(
                "SELECT * FROM usuarios WHERE id = ?", (usuario_id,)
            ).fetchone()
        return _linha_para_usuario(linha) if linha else None

    def criar_profissional(self, profissional: Profissional) -> Profissional:
        criado_em = (
            profissional.criado_em or datetime.now(timezone.utc).isoformat()
        )
        with escopo_conexao(self.caminho_banco) as conexao:
            cursor = conexao.execute(
                """
                INSERT INTO profissionais (nome, email, senha_hash, registro_profissional, especialidade, criado_em)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    profissional.nome,
                    profissional.email,
                    profissional.senha_hash,
                    profissional.registro_profissional,
                    profissional.especialidade,
                    criado_em,
                ),
            )
            profissional.id_profissional = int(cursor.lastrowid)
            profissional.criado_em = criado_em
        return profissional

    def buscar_profissional_por_email(self, email: str) -> Profissional | None:
        with escopo_conexao(self.caminho_banco) as conexao:
            linha = conexao.execute(
                "SELECT * FROM profissionais WHERE email = ?", (email,)
            ).fetchone()
        return _linha_para_profissional(linha) if linha else None

    def buscar_profissional_por_registro(
        self, registro_profissional: str
    ) -> Profissional | None:
        with escopo_conexao(self.caminho_banco) as conexao:
            linha = conexao.execute(
                "SELECT * FROM profissionais WHERE registro_profissional = ?",
                (registro_profissional,),
            ).fetchone()
        return _linha_para_profissional(linha) if linha else None

    def buscar_profissional_por_id(
        self, profissional_id: int
    ) -> Profissional | None:
        with escopo_conexao(self.caminho_banco) as conexao:
            linha = conexao.execute(
                "SELECT * FROM profissionais WHERE id = ?", (profissional_id,)
            ).fetchone()
        return _linha_para_profissional(linha) if linha else None

    def listar_profissionais(self) -> list[Profissional]:
        with escopo_conexao(self.caminho_banco) as conexao:
            linhas = conexao.execute(
                "SELECT * FROM profissionais ORDER BY nome ASC"
            ).fetchall()
        return [_linha_para_profissional(linha) for linha in linhas]
