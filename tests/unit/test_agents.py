"""
test_agents.py — Tests unitarios para la arquitectura de agentes.

Valida:
- El flujo completo de handle_turn()
- Duplicate detection
- Validación de datos
- Ejecución condicional de acciones
- Manejo de errores
"""

import pytest
from unittest.mock import Mock, MagicMock
from datetime import datetime

from src.agents.base import Agent, TurnResult
from src.models.conversation import ConversationModel
from src.models.parser import ParserModel
from src.utils.http import MockHttpClient


# Crear un agente concreto para testing (implementar métodos abstractos)
class ConcreteTestAgent(Agent):
    """
    Agente concreto para tests. Implementa los métodos abstractos
    de la clase base para poder instanciarlo y testearlo.
    """
    
    def validate_parsed_data(self, data: dict) -> None:
        """Validación simple: ambos campos deben estar presentes o ser None."""
        required_keys = {"test_field_1", "test_field_2"}
        if not ParserModel.validate_schema(data, required_keys):
            raise ValueError("Missing required keys")
    
    def should_execute_action(self, data: dict) -> bool:
        """Ejecutar si ambos campos son no-None."""
        return data.get("test_field_1") is not None and data.get("test_field_2") is not None
    
    def build_request(self, data: dict) -> dict:
        """Construir request simple."""
        return {
            "field_1": data["test_field_1"],
            "field_2": data["test_field_2"],
        }
    
    def get_endpoint(self) -> str:
        """Endpoint ficticio de prueba."""
        return "https://api.test.example/v1/action"


class TestConcreteAgentHandleTurn:
    """Suite de tests para el flujo handle_turn()."""
    
    def test_handle_turn_executes_action_when_conditions_met(self):
        """Happy path: datos válidos, acción se ejecuta."""
        # Arrange
        http_client = MockHttpClient()
        agent = ConcreteTestAgent(http_client=http_client, agent_name="TestAgent")
        
        conversation = ConversationModel(response="Test response")
        parser = ParserModel(parsed_data={
            "test_field_1": "value1",
            "test_field_2": "value2",
        })
        
        # Act
        result = agent.handle_turn(conversation, parser)
        
        # Assert
        assert result.action_executed is True
        assert "exitosamente" in result.response
        assert len(http_client.calls) == 1
        
        # Verificar que la call HTTP fue correcta
        call = http_client.get_last_call()
        assert call["url"] == "https://api.test.example/v1/action"
        assert call["body"]["field_1"] == "value1"
        assert call["body"]["field_2"] == "value2"
        assert "Authorization" in call["headers"]
    
    def test_handle_turn_skips_action_when_data_incomplete(self):
        """Edge case: datos incompletos (falta un campo) → no ejecutar."""
        http_client = MockHttpClient()
        agent = ConcreteTestAgent(http_client=http_client, agent_name="TestAgent")
        
        conversation = ConversationModel(response="Test response")
        parser = ParserModel(parsed_data={
            "test_field_1": "value1",
            "test_field_2": None,  # Falta este campo
        })
        
        result = agent.handle_turn(conversation, parser)
        
        assert result.action_executed is False
        assert "insuficientes" in result.response
        assert len(http_client.calls) == 0
    
    def test_handle_turn_adds_response_to_conversation_history(self):
        """El historial de conversación se actualiza con la respuesta."""
        http_client = MockHttpClient()
        agent = ConcreteTestAgent(http_client=http_client, agent_name="TestAgent")
        
        user_response = "Test message"
        conversation = ConversationModel(response=user_response, history=[])
        parser = ParserModel(parsed_data={
            "test_field_1": "value1",
            "test_field_2": "value2",
        })
        
        agent.handle_turn(conversation, parser)
        
        assert user_response in conversation.get_history()
    
    def test_handle_turn_returns_parsed_data_in_result(self):
        """El resultado incluye los datos parseados."""
        http_client = MockHttpClient()
        agent = ConcreteTestAgent(http_client=http_client, agent_name="TestAgent")
        
        parsed_data = {
            "test_field_1": "value1",
            "test_field_2": "value2",
        }
        conversation = ConversationModel(response="Test")
        parser = ParserModel(parsed_data=parsed_data)
        
        result = agent.handle_turn(conversation, parser)
        
        assert result.parsed_data == parsed_data


class TestConcreteAgentDuplicateDetection:
    """Suite de tests para duplicate detection."""
    
    def test_duplicate_detection_prevents_duplicate_execution(self):
        """
        Duplicate detection: mismos datos en dos turnos consecutivos
        → segunda ejecución se previene.
        """
        http_client = MockHttpClient()
        agent = ConcreteTestAgent(http_client=http_client, agent_name="TestAgent")
        
        conversation = ConversationModel(response="Test")
        parser = ParserModel(parsed_data={
            "test_field_1": "value1",
            "test_field_2": "value2",
        })
        
        # Primer turno: ejecuta
        result1 = agent.handle_turn(conversation, parser)
        assert result1.action_executed is True
        assert len(http_client.calls) == 1
        
        # Segundo turno: mismos datos → detecta duplicado
        result2 = agent.handle_turn(conversation, parser)
        assert result2.action_executed is False
        assert "duplicada" in result2.response
        assert len(http_client.calls) == 1  # No aumentó
    
    def test_duplicate_detection_allows_different_data(self):
        """
        Si los datos cambian, no es duplicado → se ejecuta de nuevo.
        """
        http_client = MockHttpClient()
        agent = ConcreteTestAgent(http_client=http_client, agent_name="TestAgent")
        
        conversation = ConversationModel(response="Test")
        
        # Primer turno
        parser1 = ParserModel(parsed_data={
            "test_field_1": "value1",
            "test_field_2": "value2",
        })
        result1 = agent.handle_turn(conversation, parser1)
        assert result1.action_executed is True
        
        # Segundo turno: datos diferentes
        parser2 = ParserModel(parsed_data={
            "test_field_1": "different_value",
            "test_field_2": "value2",
        })
        result2 = agent.handle_turn(conversation, parser2)
        assert result2.action_executed is True
        assert len(http_client.calls) == 2  # Se ejecutó de nuevo
    
    def test_duplicate_detection_ignores_none_values(self):
        """
        Duplicate detection: compara solo valores no-None.
        
        Si turno1 = {a: 1, b: None} y turno2 = {a: 1, b: None}
        → Son iguales (ambos None se ignoran).
        """
        http_client = MockHttpClient()
        agent = ConcreteTestAgent(http_client=http_client, agent_name="TestAgent")
        
        conversation = ConversationModel(response="Test")
        
        # Turno 1: un campo None, otro con valor
        parser1 = ParserModel(parsed_data={
            "test_field_1": "value1",
            "test_field_2": None,
        })
        result1 = agent.handle_turn(conversation, parser1)
        # No se ejecuta porque falta test_field_2
        assert result1.action_executed is False
        
        # Turno 2: mismo setup
        parser2 = ParserModel(parsed_data={
            "test_field_1": "value1",
            "test_field_2": None,
        })
        result2 = agent.handle_turn(conversation, parser2)
        assert result2.action_executed is False
        # No hay duplicate porque nunca se ejecutó la primera acción
    
    def test_first_execution_has_no_previous_data(self):
        """El primer turno siempre ejecuta (no hay datos previos para comparar)."""
        http_client = MockHttpClient()
        agent = ConcreteTestAgent(http_client=http_client, agent_name="TestAgent")
        
        conversation = ConversationModel(response="Test")
        parser = ParserModel(parsed_data={
            "test_field_1": "value1",
            "test_field_2": "value2",
        })
        
        # Primer turno del agente
        result = agent.handle_turn(conversation, parser)
        
        assert result.action_executed is True


class TestConcreteAgentValidation:
    """Suite de tests para validación de datos."""
    
    def test_validation_failure_returns_false_action_executed(self):
        """Si validate_parsed_data() falla, action_executed = False."""
        http_client = MockHttpClient()
        agent = ConcreteTestAgent(http_client=http_client, agent_name="TestAgent")
        
        conversation = ConversationModel(response="Test")
        # Datos que fallan validación (faltan claves)
        parser = ParserModel(parsed_data={
            "wrong_key": "value",
        })
        
        result = agent.handle_turn(conversation, parser)
        
        assert result.action_executed is False
        assert "Validación fallida" in result.response
        assert len(http_client.calls) == 0
    
    def test_validation_error_message_included_in_response(self):
        """El mensaje de error de validación aparece en el resultado."""
        http_client = MockHttpClient()
        agent = ConcreteTestAgent(http_client=http_client, agent_name="TestAgent")
        
        conversation = ConversationModel(response="Test")
        parser = ParserModel(parsed_data={"incomplete": "data"})
        
        result = agent.handle_turn(conversation, parser)
        
        assert "Validación fallida" in result.response


class TestConcreteAgentHeaders:
    """Suite de tests para headers HTTP."""
    
    def test_authorization_header_included(self):
        """Todos los requests incluyen Authorization Bearer token."""
        http_client = MockHttpClient()
        agent = ConcreteTestAgent(http_client=http_client, agent_name="TestAgent")
        
        conversation = ConversationModel(response="Test")
        parser = ParserModel(parsed_data={
            "test_field_1": "value1",
            "test_field_2": "value2",
        })
        
        agent.handle_turn(conversation, parser)
        
        call = http_client.get_last_call()
        assert call["headers"]["Authorization"] == "Bearer ringr_test_token_9f3a2c1d"
    
    def test_content_type_header_included(self):
        """Todos los requests incluyen Content-Type application/json."""
        http_client = MockHttpClient()
        agent = ConcreteTestAgent(http_client=http_client, agent_name="TestAgent")
        
        conversation = ConversationModel(response="Test")
        parser = ParserModel(parsed_data={
            "test_field_1": "value1",
            "test_field_2": "value2",
        })
        
        agent.handle_turn(conversation, parser)
        
        call = http_client.get_last_call()
        assert call["headers"]["Content-Type"] == "application/json"


class TestTurnResult:
    """Suite de tests para el dataclass TurnResult."""
    
    def test_turn_result_creation_with_all_fields(self):
        """TurnResult se crea con todos los campos."""
        result = TurnResult(
            action_executed=True,
            response="Test response",
            parsed_data={"key": "value"},
            http_response={"status": 200},
        )
        
        assert result.action_executed is True
        assert result.response == "Test response"
        assert result.parsed_data == {"key": "value"}
        assert result.http_response == {"status": 200}
    
    def test_turn_result_http_response_is_optional(self):
        """http_response puede ser None."""
        result = TurnResult(
            action_executed=False,
            response="No action",
            parsed_data={},
        )
        
        assert result.http_response is None