"""
assistance.py — AssistanceAgent para gestionar solicitudes de asistencia.

AssistanceAgent extrae solicitudes de soporte del usuario y las registra
para que un agente humano las gestione.
"""

from typing import Any

from src.agents.base import Agent
from src.models.request import AssistanceRequest
from src.utils.http import HttpClient


class AssistanceAgent(Agent):
    """
    Agente especializado en registrar solicitudes de atención al cliente.
    
    Flujo específico:
    1. Parsea: request (str con la solicitud del usuario)
    2. Valida: presente, no vacío, tipo str
    3. Decide: ejecutar si request no es vacío/None
    4. Acción: POST a https://api.ringr.assistance/v1/request
    """
    
    def __init__(self, http_client: HttpClient):
        """
        Inicializa AssistanceAgent.
        
        Args:
            http_client: Cliente HTTP para ejecutar acciones.
        """
        super().__init__(http_client=http_client, agent_name="AssistanceAgent")
    
    def validate_parsed_data(self, data: dict[str, Any]) -> None:
        """
        Valida que los datos parseados sean válidos para una solicitud de asistencia.
        
        Requisitos:
        - Clave presente: request
        - Si request no es None: debe ser str, no vacío después de strip
        
        Args:
            data: Datos parseados del parser.
        
        Raises:
            ValueError: Si los datos no son válidos.
        """
        # Validar que la clave exista
        if "request" not in data:
            raise ValueError("Missing required key: request")
        
        request_value = data.get("request")
        
        # Validar tipo (si presente)
        if request_value is not None:
            if not isinstance(request_value, str):
                raise ValueError(f"request must be str, got {type(request_value)}")
            
            # Validar que no esté vacío después de strip
            if not request_value.strip():
                raise ValueError("request cannot be empty or whitespace-only")
    
    def should_execute_action(self, data: dict[str, Any]) -> bool:
        """
        Decide si se debe registrar la solicitud.
        
        Criterio: request debe estar presente (no None) y no vacío.
        
        Args:
            data: Datos parseados validados.
        
        Returns:
            bool: True si hay una solicitud válida, False si no.
        """
        request_value = data.get("request")
        
        if request_value is None:
            return False
        
        # Verificar que no sea vacío/solo espacios
        return isinstance(request_value, str) and bool(request_value.strip())
    
    def build_request(self, data: dict[str, Any]) -> dict[str, Any]:
        """
        Construye el payload HTTP para registrar la solicitud.
        
        Usa Pydantic para validar y normalizar antes de retornar.
        
        Args:
            data: Datos parseados validados.
        
        Returns:
            dict[str, Any]: Payload HTTP listo para POST.
        
        Raises:
            ValueError: Si Pydantic rechaza los datos.
        """
        assistance_request = AssistanceRequest(
            request=data["request"].strip(),
        )
        
        return assistance_request.model_dump_json_clean()
    
    def get_endpoint(self) -> str:
        """
        Retorna el endpoint para registrar solicitudes de asistencia.
        
        Returns:
            str: URL del endpoint de Ringr.
        """
        return "https://api.ringr.assistance/v1/request"