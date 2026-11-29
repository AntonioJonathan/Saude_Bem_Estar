"""Camada Repositório para treinos e refeições."""

import sqlite3
from datetime import datetime, timezone
from typing import Any

from aplicacao.modulos.rotina.modelos import Refeicao, Treino
from aplicacao.nucleo.banco_dados import escopo_conexao


def _linha_para_treino(linha: sqlite3.Row) -> Treino:
    return Treino(
        id_treino=int(linha["id"]),
        usuario_id=int(linha["usuario_id"]),
        titulo=linha["titulo"],
        descricao=linha["descricao"],
        data_treino=linha["data_treino"],
        carga_kg=float(linha["carga_kg"]),
        gasto_calorico_kcal=float(linha["gasto_calorico_kcal"]),
        concluido=bool(linha["concluido"]),
        criado_em=linha["criado_em"],
    )


def _linha_para_refeicao(linha: sqlite3.Row) -> Refeicao:
    return Refeicao(
        id_refeicao=int(linha["id"]),
        usuario_id=int(linha["usuario_id"]),
        nome=linha["nome"],
        tipo_refeicao=linha["tipo_refeicao"],
        data_refeicao=linha["data_refeicao"],
        calorias_kcal=float(linha["calorias_kcal"]),
        proteinas_g=float(linha["proteinas_g"]),
        carboidratos_g=float(linha["carboidratos_g"]),
        gorduras_g=float(linha["gorduras_g"]),
        criado_em=linha["criado_em"],
    )


class RotinaRepositorio:
    """Repositório SQLite para persistência de treinos e refeições."""

    def __init__(self, caminho_banco: str) -> None:
        self.caminho_banco = caminho_banco

    def criar_treino(self, treino: Treino) -> Treino:
        criado_em = treino.criado_em or datetime.now(timezone.utc).isoformat()
        with escopo_conexao(self.caminho_banco) as conexao:
            cursor = conexao.execute(
                """
                INSERT INTO treinos (
                    usuario_id, titulo, descricao, data_treino,
                    carga_kg, gasto_calorico_kcal, concluido, criado_em
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    treino.usuario_id,
                    treino.titulo,
                    treino.descricao,
                    treino.data_treino,
                    treino.carga_kg,
                    treino.gasto_calorico_kcal,
                    int(treino.concluido),
                    criado_em,
                ),
            )
            treino.id_treino = int(cursor.lastrowid)
            treino.criado_em = criado_em
        return treino

    def listar_treinos(
        self, usuario_id: int, data_treino: str | None = None
    ) -> list[Treino]:
        with escopo_conexao(self.caminho_banco) as conexao:
            if data_treino:
                linhas = conexao.execute(
                    """
                    SELECT * FROM treinos
                    WHERE usuario_id = ? AND data_treino = ?
                    ORDER BY id ASC
                    """,
                    (usuario_id, data_treino),
                ).fetchall()
            else:
                linhas = conexao.execute(
                    """
                    SELECT * FROM treinos
                    WHERE usuario_id = ?
                    ORDER BY data_treino DESC, id ASC
                    """,
                    (usuario_id,),
                ).fetchall()
        return [_linha_para_treino(linha) for linha in linhas]

    def buscar_treino_por_id(self, treino_id: int) -> Treino | None:
        with escopo_conexao(self.caminho_banco) as conexao:
            linha = conexao.execute(
                "SELECT * FROM treinos WHERE id = ?", (treino_id,)
            ).fetchone()
        return _linha_para_treino(linha) if linha else None

    def atualizar_treino(
        self, treino_id: int, campos: dict[str, Any]
    ) -> Treino | None:
        permitidos = {
            "titulo",
            "descricao",
            "data_treino",
            "carga_kg",
            "gasto_calorico_kcal",
            "concluido",
        }
        atualizacoes: dict[str, Any] = {}
        for chave, valor in campos.items():
            if chave in permitidos:
                atualizacoes[chave] = (
                    int(valor) if chave == "concluido" else valor
                )

        if not atualizacoes:
            return self.buscar_treino_por_id(treino_id)

        clausula_set = ", ".join(f"{col} = ?" for col in atualizacoes)
        valores = list(atualizacoes.values()) + [treino_id]

        with escopo_conexao(self.caminho_banco) as conexao:
            conexao.execute(
                f"UPDATE treinos SET {clausula_set} WHERE id = ?", valores
            )
            linha = conexao.execute(
                "SELECT * FROM treinos WHERE id = ?", (treino_id,)
            ).fetchone()
        return _linha_para_treino(linha) if linha else None

    def excluir_treino(self, treino_id: int) -> bool:
        with escopo_conexao(self.caminho_banco) as conexao:
            cursor = conexao.execute(
                "DELETE FROM treinos WHERE id = ?", (treino_id,)
            )
        return cursor.rowcount > 0

    def criar_refeicao(self, refeicao: Refeicao) -> Refeicao:
        criado_em = (
            refeicao.criado_em or datetime.now(timezone.utc).isoformat()
        )
        with escopo_conexao(self.caminho_banco) as conexao:
            cursor = conexao.execute(
                """
                INSERT INTO refeicoes (
                    usuario_id, nome, tipo_refeicao, data_refeicao,
                    calorias_kcal, proteinas_g, carboidratos_g, gorduras_g, criado_em
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    refeicao.usuario_id,
                    refeicao.nome,
                    refeicao.tipo_refeicao,
                    refeicao.data_refeicao,
                    refeicao.calorias_kcal,
                    refeicao.proteinas_g,
                    refeicao.carboidratos_g,
                    refeicao.gorduras_g,
                    criado_em,
                ),
            )
            refeicao.id_refeicao = int(cursor.lastrowid)
            refeicao.criado_em = criado_em
        return refeicao

    def listar_refeicoes(
        self, usuario_id: int, data_refeicao: str | None = None
    ) -> list[Refeicao]:
        with escopo_conexao(self.caminho_banco) as conexao:
            if data_refeicao:
                linhas = conexao.execute(
                    """
                    SELECT * FROM refeicoes
                    WHERE usuario_id = ? AND data_refeicao = ?
                    ORDER BY id ASC
                    """,
                    (usuario_id, data_refeicao),
                ).fetchall()
            else:
                linhas = conexao.execute(
                    """
                    SELECT * FROM refeicoes
                    WHERE usuario_id = ?
                    ORDER BY data_refeicao DESC, id ASC
                    """,
                    (usuario_id,),
                ).fetchall()
        return [_linha_para_refeicao(linha) for linha in linhas]

    def buscar_refeicao_por_id(self, refeicao_id: int) -> Refeicao | None:
        with escopo_conexao(self.caminho_banco) as conexao:
            linha = conexao.execute(
                "SELECT * FROM refeicoes WHERE id = ?", (refeicao_id,)
            ).fetchone()
        return _linha_para_refeicao(linha) if linha else None

    def atualizar_refeicao(
        self, refeicao_id: int, campos: dict[str, Any]
    ) -> Refeicao | None:
        permitidos = {
            "nome",
            "tipo_refeicao",
            "data_refeicao",
            "calorias_kcal",
            "proteinas_g",
            "carboidratos_g",
            "gorduras_g",
        }
        atualizacoes = {k: v for k, v in campos.items() if k in permitidos}
        if not atualizacoes:
            return self.buscar_refeicao_por_id(refeicao_id)

        clausula_set = ", ".join(f"{col} = ?" for col in atualizacoes)
        valores = list(atualizacoes.values()) + [refeicao_id]

        with escopo_conexao(self.caminho_banco) as conexao:
            conexao.execute(
                f"UPDATE refeicoes SET {clausula_set} WHERE id = ?", valores
            )
            linha = conexao.execute(
                "SELECT * FROM refeicoes WHERE id = ?", (refeicao_id,)
            ).fetchone()
        return _linha_para_refeicao(linha) if linha else None

    def excluir_refeicao(self, refeicao_id: int) -> bool:
        with escopo_conexao(self.caminho_banco) as conexao:
            cursor = conexao.execute(
                "DELETE FROM refeicoes WHERE id = ?", (refeicao_id,)
            )
        return cursor.rowcount > 0
