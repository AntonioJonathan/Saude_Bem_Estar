"""Gerenciamento da conexão SQLite e criação do esquema relacional."""

import sqlite3
from contextlib import contextmanager
from typing import Iterator

from fastapi import Request

from aplicacao.nucleo.configuracao import CAMINHO_BANCO_PADRAO


ESQUEMA_SQL = """
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    senha_hash TEXT NOT NULL,
    peso_kg REAL,
    altura_cm REAL,
    objetivo TEXT,
    criado_em TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS profissionais (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    senha_hash TEXT NOT NULL,
    registro_profissional TEXT NOT NULL UNIQUE,
    especialidade TEXT NOT NULL,
    criado_em TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS treinos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    titulo TEXT NOT NULL,
    descricao TEXT,
    data_treino TEXT NOT NULL,
    carga_kg REAL NOT NULL DEFAULT 0,
    gasto_calorico_kcal REAL NOT NULL,
    concluido INTEGER NOT NULL DEFAULT 0,
    criado_em TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS refeicoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    nome TEXT NOT NULL,
    tipo_refeicao TEXT NOT NULL,
    data_refeicao TEXT NOT NULL,
    calorias_kcal REAL NOT NULL,
    proteinas_g REAL NOT NULL DEFAULT 0,
    carboidratos_g REAL NOT NULL DEFAULT 0,
    gorduras_g REAL NOT NULL DEFAULT 0,
    criado_em TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS agendamentos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    profissional_id INTEGER NOT NULL REFERENCES profissionais(id) ON DELETE CASCADE,
    data_hora TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('Pendente', 'Confirmado', 'Cancelado')),
    observacao TEXT,
    criado_em TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS notificacoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    profissional_id INTEGER NOT NULL REFERENCES profissionais(id) ON DELETE CASCADE,
    agendamento_id INTEGER NOT NULL REFERENCES agendamentos(id) ON DELETE CASCADE,
    mensagem TEXT NOT NULL,
    lida INTEGER NOT NULL DEFAULT 0,
    criado_em TEXT NOT NULL
);
"""


def obter_conexao(caminho_banco: str | None = None) -> sqlite3.Connection:
    """Abre conexão SQLite com Row factory e chaves estrangeiras ativadas."""
    destino = caminho_banco or CAMINHO_BANCO_PADRAO
    conexao = sqlite3.connect(destino, check_same_thread=False)
    conexao.row_factory = sqlite3.Row
    conexao.execute("PRAGMA foreign_keys = ON;")
    return conexao


@contextmanager
def escopo_conexao(
    caminho_banco: str | None = None,
) -> Iterator[sqlite3.Connection]:
    """Gerenciador de contexto que garante commit/rollback e fechamento."""
    conexao = obter_conexao(caminho_banco)
    try:
        yield conexao
        conexao.commit()
    except Exception:
        conexao.rollback()
        raise
    finally:
        conexao.close()


def inicializar_banco(caminho_banco: str | None = None) -> None:
    """Inicializa as tabelas do banco de dados caso ainda não existam."""
    with escopo_conexao(caminho_banco) as conexao:
        conexao.executescript(ESQUEMA_SQL)


def obter_caminho_banco(requisicao: Request) -> str:
    """Obtém o caminho do banco configurado no estado da aplicação FastAPI."""
    return str(
        getattr(requisicao.app.state, "caminho_banco", CAMINHO_BANCO_PADRAO)
    )
