"""
debt.py — DebtAgent para gestionar compromisos de pago.

DebtAgent extrae compromisos de pago (fecha + monto) de conversaciones
y registra los compromisos via API.
"""

from datetime import datetime
from typing import Any

from src.agents.base import Agent
from src.models.request import CommitmentRequest
from src.utils.http import HttpClient


class DebtAgent(Agent):
    """
    Agente especializado en registrar compromisos de pago de deudas.
    
    Flujo específico:
    1. Parsea: commitment_date (YYYY-MM-DD) y committed_amount (float)
    2. Valida: ambos presentes, tipos correctos, monto > 0, fecha válida
    3. Decide: ejecutar si ambos están presentes
    4. Acción: POST a https://api.ringr.debt/v1/commitment
    """
    
    def __init__(self, http_client: HttpClient):
        """
        Inicializa DebtAgent.
        
        Args:
            http_client: Cliente HTTP para ejecutar acciones.
        """
        super().__init__(http_client=http_client, agent_name="DebtAgent")
    
    def validate_parsed_data(self, data: dict[str, Any]) -> None:
        """
        Valida que los datos parseados sean válidos para un compromiso de pago.
        
        Requisitos:
        - Claves presentes: commitment_date, committed_amount
        - Si commitment_date no es None: formato YYYY-MM-DD
        - Si committed_amount no es None: debe ser float/int, > 0
        
        Args:
            data: Datos parseados del parser.
        
        Raises:
            ValueError: Si los datos no son válidos.
        """
        # Validar que las claves existan
        required_keys = {"commitment_date", "committed_amount"}
        if not all(key in data for key in required_keys):
            raise ValueError(f"Missing required keys: {required_keys}")
        
        commitment_date = data.get("commitment_date")
        committed_amount = data.get("committed_amount")
        
        # Validar fecha (si presente)
        if commitment_date is not None:
            if not isinstance(commitment_date, str):
                raise ValueError(f"commitment_date must be str, got {type(commitment_date)}")
            
            try:
                datetime.strptime(commitment_date, "%Y-%m-%d")
            except ValueError:
                raise ValueError(
                    f"commitment_date must be in YYYY-MM-DD format, got {commitment_date}"
                )
        
        # Validar monto (si presente)
        if committed_amount is not None:
            if not isinstance(committed_amount, (int, float)):
                raise ValueError(
                    f"committed_amount must be int/float, got {type(committed_amount)}"
                )
            
            if committed_amount <= 0:
                raise ValueError(f"committed_amount must be > 0, got {committed_amount}")
    
    def should_execute_action(self, data: dict[str, Any]) -> bool:
        """
        Decide si se debe registrar el compromiso.
        
        Criterio: ambos commitment_date y committed_amount deben estar presentes (no None).
        
        Args:
            data: Datos parseados validados.
        
        Returns:
            bool: True si ambos campos están presentes, False si falta alguno.
        """
        commitment_date = data.get("commitment_date")
        committed_amount = data.get("committed_amount")
        
        return commitment_date is not None and committed_amount is not None
    
    def build_request(self, data: dict[str, Any]) -> dict[str, Any]:
        """
        Construye el payload HTTP para registrar el compromiso.
        
        Usa Pydantic para validar y normalizar antes de retornar.
        
        Args:
            data: Datos parseados validados.
        
        Returns:
            dict[str, Any]: Payload HTTP listo para POST.
        
        Raises:
            ValueError: Si Pydantic rechaza los datos.
        """
        commitment_request = CommitmentRequest(
            commitment_date=data["commitment_date"],
            committed_amount=float(data["committed_amount"]),
        )
        
        return commitment_request.model_dump_json_clean()
    
    def get_endpoint(self) -> str:
        """
        Retorna el endpoint para registrar compromisos de pago.
        
        Returns:
            str: URL del endpoint de Ringr.
        """
        return "https://api.ringr.debt/v1/commitment"