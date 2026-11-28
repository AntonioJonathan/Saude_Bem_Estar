"""Configurações centrais da aplicação."""

import os


CAMINHO_BANCO_PADRAO: str = os.getenv("SAUDE_DB_PATH", "saude_bem_estar.db")
CHAVE_SECRETA: str = os.getenv(
    "SAUDE_SECRET_KEY",
    "dev-saude-bem-estar-ufpi-es2-chave-secreta",
)
TEMPO_EXPIRACAO_TOKEN_SEGUNDOS: int = 3600
