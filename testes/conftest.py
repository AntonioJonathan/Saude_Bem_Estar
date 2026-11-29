"""Fixtures compartilhadas para os testes automatizados."""

from pathlib import Path
from typing import Iterator

import pytest
from fastapi.testclient import TestClient

from aplicacao.principal import criar_aplicacao


@pytest.fixture()
def caminho_banco(tmp_path: Path) -> Path:
    """Fornece um arquivo SQLite temporário e isolado por teste."""
    return tmp_path / "teste_saude.db"


@pytest.fixture()
def cliente(caminho_banco: Path) -> Iterator[TestClient]:
    """Cria um TestClient FastAPI conectado ao banco SQLite isolado."""
    servidor = criar_aplicacao(caminho_banco=str(caminho_banco))
    with TestClient(servidor) as cliente_teste:
        yield cliente_teste