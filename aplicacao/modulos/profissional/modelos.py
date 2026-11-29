"""Entidades de domínio e esquemas do módulo de Integração Profissional."""

import re
from dataclasses import dataclass
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from aplicacao.nucleo.excecoes import ErroValidacao


STATUS_PENDENTE = "Pendente"
STATUS_CONFIRMADO = "Confirmado"
STATUS_CANCELADO = "Cancelado"

_TRANSICOES_PERMITIDAS: dict[str, set[str]] = {
    STATUS_PENDENTE: {STATUS_CONFIRMADO, STATUS_CANCELADO},
    STATUS_CONFIRMADO: {STATUS_CANCELADO},
    STATUS_CANCELADO: set(),
}

_PADRAO_DATA_HORA_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?$")


@dataclass
class Agendamento:
    """Entidade de domínio para agendamentos entre usuário e profissional."""

    id_agendamento: int | None
    usuario_id: int
    profissional_id: int
    data_hora: str
    status: str = STATUS_PENDENTE
    observacao: str | None = None
    criado_em: str = ""

    @classmethod
    def criar_agendamento(
        cls,
        usuario_id: int,
        profissional_id: int,
        data_hora: str,
        observacao: str | None = None,
    ) -> "Agendamento":
        """Cria uma nova instância de agendamento no estado inicial Pendente."""
        return cls(
            id_agendamento=None,
            usuario_id=usuario_id,
            profissional_id=profissional_id,
            data_hora=data_hora,
            status=STATUS_PENDENTE,
            observacao=observacao,
        )

    def atualizar_status(self, novo_status: str) -> None:
        """Valida e aplica a transição de status do agendamento."""
        permitidos = _TRANSICOES_PERMITIDAS.get(self.status, set())
        if novo_status not in permitidos:
            raise ErroValidacao(
                f"Transição de status inválida: {self.status} -> {novo_status}."
            )
        self.status = novo_status


@dataclass
class Notificacao:
    """Notificação enviada ao profissional após solicitação de agendamento."""

    id_notificacao: int | None
    profissional_id: int
    agendamento_id: int
    mensagem: str
    lida: bool = False
    criado_em: str = ""


class AgendamentoSolicitacao(BaseModel):
    """Esquema para solicitação de agendamento pelo usuário."""

    profissional_id: int = Field(..., gt=0)
    data_hora: str
    observacao: str | None = Field(default=None, max_length=300)

    @field_validator("data_hora")
    @classmethod
    def _validar_data_hora(cls, valor: str) -> str:
        limpo = valor.strip()
        if not _PADRAO_DATA_HORA_ISO.match(limpo):
            raise ValueError(
                "data_hora deve seguir o formato ISO AAAA-MM-DDTHH:MM."
            )
        try:
            convertido = datetime.fromisoformat(limpo)
        except ValueError as exc:
            raise ValueError("Data e hora inválidas.") from exc
        return convertido.strftime("%Y-%m-%dT%H:%M")