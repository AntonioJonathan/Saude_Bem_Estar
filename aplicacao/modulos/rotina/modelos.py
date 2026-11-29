"""Entidades de domínio e esquemas do módulo de Automação e Rotina."""

from dataclasses import dataclass
from datetime import date

from pydantic import BaseModel, Field, field_validator


def validar_data_iso(valor: str) -> str:
    """Valida string de data no formato ISO AAAA-MM-DD."""
    limpo = valor.strip()
    try:
        convertido = date.fromisoformat(limpo)
    except ValueError as exc:
        raise ValueError("Data deve estar no formato AAAA-MM-DD.") from exc
    return convertido.isoformat()


@dataclass
class Treino:
    """Entidade de treino diário do usuário."""

    id_treino: int | None
    usuario_id: int
    titulo: str
    descricao: str | None
    data_treino: str
    carga_kg: float
    gasto_calorico_kcal: float
    concluido: bool = False
    criado_em: str = ""


@dataclass
class Refeicao:
    """Entidade de registro alimentar diário do usuário."""

    id_refeicao: int | None
    usuario_id: int
    nome: str
    tipo_refeicao: str
    data_refeicao: str
    calorias_kcal: float
    proteinas_g: float = 0.0
    carboidratos_g: float = 0.0
    gorduras_g: float = 0.0
    criado_em: str = ""


@dataclass
class Alerta:
    """Alerta organizacional gerado automaticamente para a rotina diária."""

    tipo: str
    prioridade: str
    mensagem: str


class TreinoCadastro(BaseModel):
    """Esquema de criação de treino com validação de limites."""

    titulo: str = Field(..., min_length=2, max_length=120)
    descricao: str | None = Field(default=None, max_length=400)
    data_treino: str
    carga_kg: float = Field(default=0.0, ge=0, le=1000)
    gasto_calorico_kcal: float = Field(..., gt=0, le=5000)

    @field_validator("titulo")
    @classmethod
    def _limpar_titulo(cls, valor: str) -> str:
        limpo = valor.strip()
        if len(limpo) < 2:
            raise ValueError("Título do treino deve ter pelo menos 2 caracteres.")
        return limpo

    @field_validator("data_treino")
    @classmethod
    def _validar_data(cls, valor: str) -> str:
        return validar_data_iso(valor)


class TreinoAtualizacao(BaseModel):
    """Esquema para atualização parcial ou total de treino."""

    titulo: str | None = Field(default=None, min_length=2, max_length=120)
    descricao: str | None = Field(default=None, max_length=400)
    data_treino: str | None = None
    carga_kg: float | None = Field(default=None, ge=0, le=1000)
    gasto_calorico_kcal: float | None = Field(default=None, gt=0, le=5000)
    concluido: bool | None = None

    @field_validator("titulo")
    @classmethod
    def _limpar_titulo(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        limpo = valor.strip()
        if len(limpo) < 2:
            raise ValueError("Título do treino deve ter pelo menos 2 caracteres.")
        return limpo

    @field_validator("data_treino")
    @classmethod
    def _validar_data(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        return validar_data_iso(valor)


class TreinoConclusao(BaseModel):
    """Esquema opcional para definir conclusão do treino."""

    concluido: bool = True


class RefeicaoCadastro(BaseModel):
    """Esquema de criação de refeição no diário alimentar."""

    nome: str = Field(..., min_length=2, max_length=120)
    tipo_refeicao: str = Field(..., min_length=2, max_length=60)
    data_refeicao: str
    calorias_kcal: float = Field(..., gt=0, le=10000)
    proteinas_g: float = Field(default=0.0, ge=0, le=1000)
    carboidratos_g: float = Field(default=0.0, ge=0, le=1000)
    gorduras_g: float = Field(default=0.0, ge=0, le=1000)

    @field_validator("nome", "tipo_refeicao")
    @classmethod
    def _limpar_texto(cls, valor: str) -> str:
        limpo = valor.strip()
        if len(limpo) < 2:
            raise ValueError("Campo deve ter pelo menos 2 caracteres.")
        return limpo

    @field_validator("data_refeicao")
    @classmethod
    def _validar_data(cls, valor: str) -> str:
        return validar_data_iso(valor)


class RefeicaoAtualizacao(BaseModel):
    """Esquema para atualização de refeição registrada."""

    nome: str | None = Field(default=None, min_length=2, max_length=120)
    tipo_refeicao: str | None = Field(default=None, min_length=2, max_length=60)
    data_refeicao: str | None = None
    calorias_kcal: float | None = Field(default=None, gt=0, le=10000)
    proteinas_g: float | None = Field(default=None, ge=0, le=1000)
    carboidratos_g: float | None = Field(default=None, ge=0, le=1000)
    gorduras_g: float | None = Field(default=None, ge=0, le=1000)

    @field_validator("nome", "tipo_refeicao")
    @classmethod
    def _limpar_texto(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        limpo = valor.strip()
        if len(limpo) < 2:
            raise ValueError("Campo deve ter pelo menos 2 caracteres.")
        return limpo

    @field_validator("data_refeicao")
    @classmethod
    def _validar_data(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        return validar_data_iso(valor)
