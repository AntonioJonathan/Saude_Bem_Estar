"""Camada Repositório para agendamentos e notificações profissionais."""

import sqlite3
from datetime import datetime, timezone

from aplicacao.modulos.profissional.modelos import (
    STATUS_CANCELADO,
    Agendamento,
    Notificacao,
)
from aplicacao.nucleo.banco_dados import escopo_conexao


def _linha_para_agendamento(linha: sqlite3.Row) -> Agendamento:
    return Agendamento(
        id_agendamento=int(linha["id"]),
        usuario_id=int(linha["usuario_id"]),
        profissional_id=int(linha["profissional_id"]),
        data_hora=linha["data_hora"],
        status=linha["status"],
        observacao=linha["observacao"],
        criado_em=linha["criado_em"],
    )


def _linha_para_notificacao(linha: sqlite3.Row) -> Notificacao:
    return Notificacao(
        id_notificacao=int(linha["id"]),
        profissional_id=int(linha["profissional_id"]),
        agendamento_id=int(linha["agendamento_id"]),
        mensagem=linha["mensagem"],
        lida=bool(linha["lida"]),
        criado_em=linha["criado_em"],
    )


class AgendamentoRepositorio:
    """Repositório SQLite para agendamentos e notificações."""

    def __init__(self, caminho_banco: str) -> None:
        self.caminho_banco = caminho_banco

    def profissional_existe(self, profissional_id: int) -> bool:
        with escopo_conexao(self.caminho_banco) as conexao:
            linha = conexao.execute(
                "SELECT 1 FROM profissionais WHERE id = ?",
                (profissional_id,),
            ).fetchone()
        return linha is not None

    def verificar_disponibilidade(
        self, profissional_id: int, data_hora: str
    ) -> bool:
        """Retorna True se o profissional não possui agendamento ativo no horário."""
        with escopo_conexao(self.caminho_banco) as conexao:
            linha = conexao.execute(
                """
                SELECT 1 FROM agendamentos
                WHERE profissional_id = ?
                  AND data_hora = ?
                  AND status != ?
                """,
                (profissional_id, data_hora, STATUS_CANCELADO),
            ).fetchone()
        return linha is None

    def salvar(self, agendamento: Agendamento) -> Agendamento:
        criado_em = (
            agendamento.criado_em or datetime.now(timezone.utc).isoformat()
        )
        with escopo_conexao(self.caminho_banco) as conexao:
            cursor = conexao.execute(
                """
                INSERT INTO agendamentos (usuario_id, profissional_id, data_hora, status, observacao, criado_em)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    agendamento.usuario_id,
                    agendamento.profissional_id,
                    agendamento.data_hora,
                    agendamento.status,
                    agendamento.observacao,
                    criado_em,
                ),
            )
            agendamento.id_agendamento = int(cursor.lastrowid)
            agendamento.criado_em = criado_em
        return agendamento

    def buscar_por_id(self, agendamento_id: int) -> Agendamento | None:
        with escopo_conexao(self.caminho_banco) as conexao:
            linha = conexao.execute(
                "SELECT * FROM agendamentos WHERE id = ?", (agendamento_id,)
            ).fetchone()
        return _linha_para_agendamento(linha) if linha else None

    def listar_por_usuario(
        self, usuario_id: int, prefixo_data: str | None = None
    ) -> list[Agendamento]:
        with escopo_conexao(self.caminho_banco) as conexao:
            if prefixo_data:
                linhas = conexao.execute(
                    """
                    SELECT * FROM agendamentos
                    WHERE usuario_id = ? AND data_hora LIKE ?
                    ORDER BY data_hora ASC
                    """,
                    (usuario_id, f"{prefixo_data}%"),
                ).fetchall()
            else:
                linhas = conexao.execute(
                    """
                    SELECT * FROM agendamentos
                    WHERE usuario_id = ?
                    ORDER BY data_hora ASC
                    """,
                    (usuario_id,),
                ).fetchall()
        return [_linha_para_agendamento(linha) for linha in linhas]

    def listar_por_profissional(
        self, profissional_id: int, prefixo_data: str | None = None
    ) -> list[Agendamento]:
        with escopo_conexao(self.caminho_banco) as conexao:
            if prefixo_data:
                linhas = conexao.execute(
                    """
                    SELECT * FROM agendamentos
                    WHERE profissional_id = ? AND data_hora LIKE ?
                    ORDER BY data_hora ASC
                    """,
                    (profissional_id, f"{prefixo_data}%"),
                ).fetchall()
            else:
                linhas = conexao.execute(
                    """
                    SELECT * FROM agendamentos
                    WHERE profissional_id = ?
                    ORDER BY data_hora ASC
                    """,
                    (profissional_id,),
                ).fetchall()
        return [_linha_para_agendamento(linha) for linha in linhas]

    def atualizar_status(
        self, agendamento_id: int, status: str
    ) -> Agendamento | None:
        with escopo_conexao(self.caminho_banco) as conexao:
            conexao.execute(
                "UPDATE agendamentos SET status = ? WHERE id = ?",
                (status, agendamento_id),
            )
            linha = conexao.execute(
                "SELECT * FROM agendamentos WHERE id = ?", (agendamento_id,)
            ).fetchone()
        return _linha_para_agendamento(linha) if linha else None

    def salvar_notificacao(self, notificacao: Notificacao) -> Notificacao:
        criado_em = (
            notificacao.criado_em or datetime.now(timezone.utc).isoformat()
        )
        with escopo_conexao(self.caminho_banco) as conexao:
            cursor = conexao.execute(
                """
                INSERT INTO notificacoes (profissional_id, agendamento_id, mensagem, lida, criado_em)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    notificacao.profissional_id,
                    notificacao.agendamento_id,
                    notificacao.mensagem,
                    int(notificacao.lida),
                    criado_em,
                ),
            )
            notificacao.id_notificacao = int(cursor.lastrowid)
            notificacao.criado_em = criado_em
        return notificacao

    def listar_notificacoes_profissional(
        self, profissional_id: int
    ) -> list[Notificacao]:
        with escopo_conexao(self.caminho_banco) as conexao:
            linhas = conexao.execute(
                """
                SELECT * FROM notificacoes
                WHERE profissional_id = ?
                ORDER BY id DESC
                """,
                (profissional_id,),
            ).fetchall()
        return [_linha_para_notificacao(linha) for linha in linhas]