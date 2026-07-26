"""
request.py — Modelos Pydantic para requests HTTP.

Define la estructura de los payloads que se envían a los endpoints ficticiios,
con validación de tipos y reglas de negocio.
"""

from pydantic import BaseModel, field_validator
from typing import Optional
from datetime import date


class CommitmentRequest(BaseModel):
    """
    Request para registrar un compromiso de pago (DebtAgent).
    
    Campos:
        commitment_date: Fecha comprometida de pago (YYYY-MM-DD).
        committed_amount: Monto comprometido (debe ser > 0).
    """
    commitment_date: str
    committed_amount: float
    
    @field_validator('committed_amount')
    @classmethod
    def amount_must_be_positive(cls, v: float) -> float:
        """Valida que el monto sea positivo."""
        if v <= 0:
            raise ValueError('committed_amount must be > 0')
        return v
    
    @field_validator('commitment_date')
    @classmethod
    def date_format_valid(cls, v: str) -> str:
        """Valida que la fecha esté en formato YYYY-MM-DD."""
        try:
            date.fromisoformat(v)
        except ValueError:
            raise ValueError('commitment_date must be in YYYY-MM-DD format')
        return v
    
    def model_dump_json_clean(self) -> dict:
        """
        Convierte el modelo a dict JSON limpio (sin None values).
        
        Returns:
            dict: Payload listo para POST.
        """
        return self.model_dump(exclude_none=True)


class AssistanceRequest(BaseModel):
    """
    Request para registrar una solicitud de asistencia (AssistanceAgent).
    
    Campos:
        request: Descripción de la solicitud del usuario.
    """
    request: str
    
    @field_validator('request')
    @classmethod
    def request_not_empty(cls, v: str) -> str:
        """Valida que la solicitud no esté vacía."""
        if not v or not v.strip():
            raise ValueError('request cannot be empty')
        return v.strip()
    
    def model_dump_json_clean(self) -> dict:
        """
        Convierte el modelo a dict JSON limpio.
        
        Returns:
            dict: Payload listo para POST.
        """
        return self.model_dump(exclude_none=True)


from pydantic import ConfigDict

class HttpResponse(BaseModel):
    """
    Respuesta simulada de un endpoint HTTP.
    
    Campos:
        status_code: Código HTTP (200, 400, 500, etc).
        body: Body de la respuesta (dict JSON).
    """
    status_code: int
    body: dict = {}
    
    model_config = ConfigDict(arbitrary_types_allowed=True)