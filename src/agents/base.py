"""
base.py — Clase base abstracta para agentes conversacionales.

Define la arquitectura común de todos los agentes:
- Ciclo de vida: handle_turn()
- Validación y normalización de datos
- Ejecución de acciones con duplicate detection
- Logging de decisiones
"""

from abc import ABC, abstractmethod
from typing import Any, Optional
from dataclasses import dataclass, field
from datetime import datetime

from src.models.conversation import ConversationModel
from src.models.parser import ParserModel
from src.utils.http import HttpClient


@dataclass
class TurnResult:
    """
    Resultado de un turno de ejecución del agente.
    
    Attributes:
        action_executed: Si una acción externa fue ejecutada.
        response: Descripción de qué pasó.
        parsed_data: Datos que se extrajeron en este turno.
        http_response: Respuesta del endpoint HTTP (si se ejecutó una acción).
    """
    action_executed: bool
    response: str
    parsed_data: dict[str, Any]
    http_response: Optional[dict[str, Any]] = None


class Agent(ABC):
    """
    Clase base abstracta para agentes conversacionales.
    
    Responsabilidades:
    1. Obtener respuesta del usuario via ConversationModel
    2. Parsear datos relevantes via ParserModel
    3. Validar y normalizar los datos parseados
    4. Decidir si se ejecuta una acción externa
    5. Ejecutar la acción (HTTP POST simulado)
    6. Detectar y prevenir duplicados
    
    Subclases deben implementar:
    - validate_parsed_data(): Validación específica del agente
    - should_execute_action(): Lógica para decidir si ejecutar
    - build_request(): Construir el payload HTTP
    """
    
    def __init__(self, http_client: HttpClient, agent_name: str):
        """
        Inicializa el agente.
        
        Args:
            http_client: Cliente HTTP para ejecutar acciones.
            agent_name: Nombre descriptivo del agente (para logging).
        """
        self.http_client = http_client
        self.agent_name = agent_name
        
        # Duplicate detection: guardamos el último conjunto de datos que generó una acción
        self._last_executed_data: Optional[dict[str, Any]] = None
        self._last_execution_timestamp: Optional[datetime] = None
    
    def handle_turn(
        self,
        conversation: ConversationModel,
        parser: ParserModel,
    ) -> TurnResult:
        """
        Maneja un turno completo de conversación.
        
        Flujo:
        1. Obtener respuesta del usuario
        2. Parsear datos de la conversación
        3. Validar los datos parseados
        4. Decidir si ejecutar una acción
        5. Si sí, construir request y ejecutar
        6. Retornar resultado
        
        Args:
            conversation: Modelo de conversación.
            parser: Modelo parser para extraer datos.
        
        Returns:
            TurnResult: Resultado del turno (acción ejecutada, respuesta, datos).
        
        Raises:
            ValueError: Si los datos parseados son inválidos.
        """
        # 1. Obtener respuesta del usuario
        user_response = conversation.answer_user()
        conversation.add_to_history(user_response)
        
        # 2. Parsear datos
        parsed_data = parser.parse_data()
        
        # 3. Validar datos parseados
        try:
            self.validate_parsed_data(parsed_data)
        except ValueError as e:
            return TurnResult(
                action_executed=False,
                response=f"Validación fallida: {str(e)}",
                parsed_data=parsed_data,
            )
        
        # 4. Decidir si ejecutar acción
        should_execute = self.should_execute_action(parsed_data)
        
        if not should_execute:
            return TurnResult(
                action_executed=False,
                response="Datos insuficientes para ejecutar acción",
                parsed_data=parsed_data,
            )
        
        # 5. Detectar duplicados
        if self._is_duplicate(parsed_data):
            return TurnResult(
                action_executed=False,
                response="Acción duplicada detectada, no ejecutando",
                parsed_data=parsed_data,
            )
        
        # 6. Construir y ejecutar request
        try:
            request_payload = self.build_request(parsed_data)
            endpoint = self.get_endpoint()
            
            http_response = self.http_client.post(
                url=endpoint,
                headers=self._build_headers(),
                body=request_payload,
            )
            
            # Guardar que ejecutamos esta acción (para duplicate detection)
            self._last_executed_data = parsed_data.copy()
            self._last_execution_timestamp = datetime.now()
            
            return TurnResult(
                action_executed=True,
                response=f"Acción ejecutada exitosamente en {self.agent_name}",
                parsed_data=parsed_data,
                http_response=http_response,
            )
        
        except Exception as e:
            return TurnResult(
                action_executed=False,
                response=f"Error ejecutando acción: {str(e)}",
                parsed_data=parsed_data,
            )
    
    def _is_duplicate(self, current_data: dict[str, Any]) -> bool:
        """
        Detecta si los datos actuales son un duplicado del último turno ejecutado.
        
        Compara los datos relevantes (excluyendo None). Si son idénticos al turno
        anterior que ejecutó una acción, es un duplicado.
        
        Args:
            current_data: Datos del turno actual.
        
        Returns:
            bool: True si es un duplicado, False si no.
        """
        if self._last_executed_data is None:
            return False
        
        # Filtrar None values para comparación
        current_clean = {k: v for k, v in current_data.items() if v is not None}
        last_clean = {k: v for k, v in self._last_executed_data.items() if v is not None}
        
        return current_clean == last_clean
    
    def _build_headers(self) -> dict[str, str]:
        """
        Construye los headers HTTP comunes a todas las requests.
        
        Returns:
            dict[str, str]: Headers con Authorization Bearer token.
        """
        return {
            "Authorization": "Bearer ringr_test_token_9f3a2c1d",
            "Content-Type": "application/json",
        }
    
    # ===== Métodos abstractos (subclases deben implementar) =====
    
    @abstractmethod
    def validate_parsed_data(self, data: dict[str, Any]) -> None:
        """
        Valida que los datos parseados sean válidos para este agente.
        
        Debe lanzar ValueError si hay problema.
        
        Args:
            data: Datos parseados del parser.
        
        Raises:
            ValueError: Si los datos no son válidos.
        """
        pass
    
    @abstractmethod
    def should_execute_action(self, data: dict[str, Any]) -> bool:
        """
        Decide si se debe ejecutar una acción basado en los datos.
        
        Por ejemplo: DebtAgent ejecuta si tiene fecha Y monto.
        AssistanceAgent ejecuta si tiene solicitud.
        
        Args:
            data: Datos parseados.
        
        Returns:
            bool: True si se debe ejecutar, False si no.
        """
        pass
    
    @abstractmethod
    def build_request(self, data: dict[str, Any]) -> dict[str, Any]:
        """
        Construye el payload HTTP basado en los datos.
        
        Args:
            data: Datos parseados validados.
        
        Returns:
            dict[str, Any]: Payload HTTP.
        """
        pass
    
    @abstractmethod
    def get_endpoint(self) -> str:
        """
        Retorna el endpoint HTTP donde se ejecutará la acción.
        
        Returns:
            str: URL del endpoint.
        """
        pass