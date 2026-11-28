"""Utilitários de segurança: hash PBKDF2, JWT HS256 e autorização por perfil."""

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from aplicacao.nucleo.configuracao import (
    CHAVE_SECRETA,
    TEMPO_EXPIRACAO_TOKEN_SEGUNDOS,
)
from aplicacao.nucleo.excecoes import ErroNaoAutorizado, ErroProibido


_ITERACOES_PBKDF2 = 120_000
_esquema_bearer = HTTPBearer(auto_error=False)


def gerar_hash_senha(senha: str) -> str:
    """Gera hash seguro com salt aleatório usando PBKDF2-HMAC-SHA256."""
    sal_hex = secrets.token_hex(16)
    derivado = hashlib.pbkdf2_hmac(
        "sha256",
        senha.encode("utf-8"),
        bytes.fromhex(sal_hex),
        _ITERACOES_PBKDF2,
    )
    return f"pbkdf2_sha256${_ITERACOES_PBKDF2}${sal_hex}${derivado.hex()}"


def verificar_senha(senha: str, senha_hash: str) -> bool:
    """Verifica a senha em texto puro contra o hash armazenado."""
    try:
        algoritmo, iteracoes_str, sal_hex, hash_esperado = senha_hash.split(
            "$", 3
        )
        if algoritmo != "pbkdf2_sha256":
            return False
        iteracoes = int(iteracoes_str)
        derivado = hashlib.pbkdf2_hmac(
            "sha256",
            senha.encode("utf-8"),
            bytes.fromhex(sal_hex),
            iteracoes,
        )
        return hmac.compare_digest(derivado.hex(), hash_esperado)
    except (ValueError, TypeError):
        return False


def _codificar_base64url(dados: bytes) -> str:
    return base64.urlsafe_b64encode(dados).rstrip(b"=").decode("ascii")


def _decodificar_base64url(dados: str) -> bytes:
    preenchimento = "=" * (-len(dados) % 4)
    return base64.urlsafe_b64decode(dados + preenchimento)


def criar_token_acesso(
    id_ator: int,
    tipo_perfil: str,
    email: str,
    chave_secreta: str = CHAVE_SECRETA,
    tempo_vida_segundos: int = TEMPO_EXPIRACAO_TOKEN_SEGUNDOS,
) -> str:
    """Cria um token JWT assinado com HS256 (RFC 7519)."""
    agora = int(time.time())
    cabecalho = {"alg": "HS256", "typ": "JWT"}
    carga = {
        "sub": str(id_ator),
        "tipo_perfil": tipo_perfil,
        "email": email,
        "iat": agora,
        "exp": agora + tempo_vida_segundos,
    }
    cabecalho_b64 = _codificar_base64url(
        json.dumps(cabecalho, separators=(",", ":"), sort_keys=True).encode(
            "utf-8"
        )
    )
    carga_b64 = _codificar_base64url(
        json.dumps(carga, separators=(",", ":"), sort_keys=True).encode(
            "utf-8"
        )
    )
    conteudo_assinatura = f"{cabecalho_b64}.{carga_b64}".encode("ascii")
    assinatura = hmac.new(
        chave_secreta.encode("utf-8"), conteudo_assinatura, hashlib.sha256
    ).digest()
    return (
        f"{cabecalho_b64}.{carga_b64}.{_codificar_base64url(assinatura)}"
    )


def decodificar_token_acesso(
    token: str, chave_secreta: str = CHAVE_SECRETA
) -> dict[str, Any]:
    """Valida assinatura e expiração de um token JWT HS256."""
    partes = token.split(".")
    if len(partes) != 3:
        raise ErroNaoAutorizado("Token de autenticação malformado.")

    cabecalho_b64, carga_b64, assinatura_b64 = partes
    conteudo_assinatura = f"{cabecalho_b64}.{carga_b64}".encode("ascii")
    assinatura_esperada = hmac.new(
        chave_secreta.encode("utf-8"), conteudo_assinatura, hashlib.sha256
    ).digest()

    try:
        assinatura_informada = _decodificar_base64url(assinatura_b64)
        cabecalho = json.loads(
            _decodificar_base64url(cabecalho_b64).decode("utf-8")
        )
        carga = json.loads(_decodificar_base64url(carga_b64).decode("utf-8"))
    except (ValueError, json.JSONDecodeError) as exc:
        raise ErroNaoAutorizado("Token de autenticação inválido.") from exc

    if cabecalho.get("alg") != "HS256":
        raise ErroNaoAutorizado("Algoritmo de token não suportado.")

    if not hmac.compare_digest(assinatura_informada, assinatura_esperada):
        raise ErroNaoAutorizado("Assinatura do token inválida.")

    expiracao = carga.get("exp")
    if not isinstance(expiracao, int) or int(time.time()) >= expiracao:
        raise ErroNaoAutorizado("Token de autenticação expirado.")

    if "sub" not in carga or "tipo_perfil" not in carga:
        raise ErroNaoAutorizado("Token sem campos obrigatórios.")

    return carga


def obter_ator_autenticado(
    credenciais: HTTPAuthorizationCredentials | None = Depends(
        _esquema_bearer
    ),
) -> dict[str, Any]:
    """Extrai e valida o usuário ou profissional autenticado via Bearer token."""
    if credenciais is None or credenciais.scheme.lower() != "bearer":
        raise ErroNaoAutorizado("Autenticação obrigatória via token Bearer.")

    carga = decodificar_token_acesso(credenciais.credentials)
    try:
        id_ator = int(carga["sub"])
    except (ValueError, TypeError) as exc:
        raise ErroNaoAutorizado("Identificador do token inválido.") from exc

    return {
        "id": id_ator,
        "tipo_perfil": str(carga["tipo_perfil"]),
        "email": str(carga.get("email", "")),
    }


def exigir_usuario(
    ator: dict[str, Any] = Depends(obter_ator_autenticado),
) -> dict[str, Any]:
    """Garante que o ator autenticado possui perfil de usuário comum (aluno)."""
    if ator["tipo_perfil"] != "usuario":
        raise ErroProibido("Acesso permitido apenas para usuários comuns.")
    return ator


def exigir_profissional(
    ator: dict[str, Any] = Depends(obter_ator_autenticado),
) -> dict[str, Any]:
    """Garante que o ator autenticado possui perfil de profissional de saúde."""
    if ator["tipo_perfil"] != "profissional":
        raise ErroProibido(
            "Acesso permitido apenas para profissionais de saúde."
        )
    return ator
