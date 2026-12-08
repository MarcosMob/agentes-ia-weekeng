"""Schemas Pydantic v2 para validação e serialização de eventos."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator


class EventCreate(BaseModel):
    """Schema de entrada para criação de um novo evento da Semana Acadêmica."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(
        ...,
        min_length=1,
        max_length=150,
        description="Título do evento da Semana Acadêmica.",
    )
    speaker: str = Field(
        ...,
        min_length=1,
        max_length=120,
        description="Nome do palestrante ou responsável pelo evento.",
    )
    capacity: StrictInt = Field(
        ...,
        gt=0,
        le=10000,
        description="Capacidade máxima de participantes do evento.",
    )

    @field_validator("capacity", mode="before")
    @classmethod
    def reject_boolean_capacity(cls, value: object) -> object:
        """Rejeita valores booleanos no campo de capacidade."""
        if isinstance(value, bool):
            raise ValueError("A capacidade deve ser um número inteiro válido.")
        return value


class EventResponse(BaseModel):
    """Schema de resposta representando um evento cadastrado."""

    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., gt=0, description="Identificador único do evento.")
    title: str = Field(
        ...,
        min_length=1,
        max_length=150,
        description="Título do evento da Semana Acadêmica.",
    )
    speaker: str = Field(
        ...,
        min_length=1,
        max_length=120,
        description="Nome do palestrante ou responsável pelo evento.",
    )
    capacity: int = Field(
        ...,
        gt=0,
        le=10000,
        description="Capacidade máxima de participantes do evento.",
    )
    created_at: datetime = Field(
        ...,
        description="Data e hora de criação do evento em UTC (ISO-8601).",
    )
