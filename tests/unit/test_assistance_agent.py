"""
test_assistance_agent.py — Tests unitarios para AssistanceAgent.

Valida:
- Validación de request
- Ejecución condicional (request no vacío)
- Duplicate detection
- Headers y payload correctos
- Edge cases (strings vacíos, whitespace, etc)
"""

import pytest

from src.agents.assistance import AssistanceAgent
from src.models.conversation import ConversationModel
from src.models.parser import ParserModel
from src.utils.http import MockHttpClient


class TestAssistanceAgentValidation:
    """Suite de tests para validación de AssistanceAgent."""
    
    def test_validate_raises_error_missing_request_key(self):
        """Levanta error si falta clave request."""
        agent = AssistanceAgent(http_client=MockHttpClient())
        
        data = {"other_field": "value"}
        
        with pytest.raises(ValueError, match="Missing required key: request"):
            agent.validate_parsed_data(data)
    
    def test_validate_accepts_none_request(self):
        """No levanta error si request es None."""
        agent = AssistanceAgent(http_client=MockHttpClient())
        
        data = {"request": None}
        
        # No debe lanzar excepción
        agent.validate_parsed_data(data)
    
    def test_validate_raises_error_request_not_string(self):
        """Levanta error si request no es string."""
        agent = AssistanceAgent(http_client=MockHttpClient())
        
        data = {"request": 12345}  # integer, no string
        
        with pytest.raises(ValueError, match="request must be str"):
            agent.validate_parsed_data(data)
    
    def test_validate_raises_error_request_empty_string(self):
        """Levanta error si request es string vacío."""
        agent = AssistanceAgent(http_client=MockHttpClient())
        
        data = {"request": ""}
        
        with pytest.raises(ValueError, match="cannot be empty"):
            agent.validate_parsed_data(data)
    
    def test_validate_raises_error_request_only_whitespace(self):
        """Levanta error si request solo tiene espacios."""
        agent = AssistanceAgent(http_client=MockHttpClient())
        
        data = {"request": "   \n\t  "}
        
        with pytest.raises(ValueError, match="cannot be empty or whitespace-only"):
            agent.validate_parsed_data(data)
    
    def test_validate_accepts_valid_request(self):
        """Acepta request válido (no vacío)."""
        agent = AssistanceAgent(http_client=MockHttpClient())
        
        data = {"request": "Tengo un problema con mi factura"}
        
        agent.validate_parsed_data(data)
    
    def test_validate_accepts_request_with_whitespace_trimmed(self):
        """Acepta request con espacios (se trimean)."""
        agent = AssistanceAgent(http_client=MockHttpClient())
        
        data = {"request": "  Tengo una pregunta  "}
        
        agent.validate_parsed_data(data)


class TestAssistanceAgentShouldExecuteAction:
    """Suite de tests para lógica de should_execute_action."""
    
    def test_should_execute_when_request_present(self):
        """Ejecutar si request no es None y no está vacío."""
        agent = AssistanceAgent(http_client=MockHttpClient())
        
        data = {"request": "Necesito ayuda"}
        
        assert agent.should_execute_action(data) is True
    
    def test_should_not_execute_when_request_none(self):
        """No ejecutar si request es None."""
        agent = AssistanceAgent(http_client=MockHttpClient())
        
        data = {"request": None}
        
        assert agent.should_execute_action(data) is False
    
    def test_should_not_execute_when_request_empty(self):
        """No ejecutar si request está vacío."""
        agent = AssistanceAgent(http_client=MockHttpClient())
        
        data = {"request": ""}
        
        assert agent.should_execute_action(data) is False
    
    def test_should_not_execute_when_request_whitespace_only(self):
        """No ejecutar si request solo tiene espacios."""
        agent = AssistanceAgent(http_client=MockHttpClient())
        
        data = {"request": "   \t\n  "}
        
        assert agent.should_execute_action(data) is False


class TestAssistanceAgentHandleTurn:
    """Suite de tests para handle_turn() de AssistanceAgent."""
    
    def test_handle_turn_executes_assistance_request_with_valid_data(self):
        """Happy path: AssistanceAgent ejecuta POST correctamente."""
        http_client = MockHttpClient()
        agent = AssistanceAgent(http_client=http_client)
        
        conversation = ConversationModel(response="Tengo un problema con mi factura")
        parser = ParserModel(parsed_data={
            "request": "Necesito reportar un problema de facturación",
        })
        
        result = agent.handle_turn(conversation, parser)
        
        assert result.action_executed is True
        
        # Verificar que se hizo la call HTTP
        call = http_client.get_last_call()
        assert call["url"] == "https://api.ringr.assistance/v1/request"
        assert call["body"]["request"] == "Necesito reportar un problema de facturación"
    
    def test_handle_turn_skips_execution_with_empty_request(self):
        """No ejecuta si request está vacío."""
        http_client = MockHttpClient()
        agent = AssistanceAgent(http_client=http_client)
        
        conversation = ConversationModel(response="Test")
        parser = ParserModel(parsed_data={
            "request": "",
        })
        
        result = agent.handle_turn(conversation, parser)
        
        assert result.action_executed is False
        assert "Validación fallida" in result.response
        assert len(http_client.calls) == 0
    
    def test_handle_turn_skips_execution_with_none_request(self):
        """No ejecuta si request es None."""
        http_client = MockHttpClient()
        agent = AssistanceAgent(http_client=http_client)
        
        conversation = ConversationModel(response="Test")
        parser = ParserModel(parsed_data={
            "request": None,
        })
        
        result = agent.handle_turn(conversation, parser)
        
        assert result.action_executed is False
        assert "insuficientes" in result.response
        assert len(http_client.calls) == 0
    
    def test_handle_turn_duplicate_detection_prevents_duplicate_request(self):
        """Duplicate detection: no registra misma solicitud dos veces."""
        http_client = MockHttpClient()
        agent = AssistanceAgent(http_client=http_client)
        
        conversation = ConversationModel(response="Test")
        parser = ParserModel(parsed_data={
            "request": "Necesito ayuda con mi cuenta",
        })
        
        # Primer turno
        result1 = agent.handle_turn(conversation, parser)
        assert result1.action_executed is True
        assert len(http_client.calls) == 1
        
        # Segundo turno con misma solicitud
        result2 = agent.handle_turn(conversation, parser)
        assert result2.action_executed is False
        assert "duplicada" in result2.response
        assert len(http_client.calls) == 1  # No aumentó
    
    def test_handle_turn_allows_different_requests(self):
        """Si el request cambia, se permite ejecutar de nuevo."""
        http_client = MockHttpClient()
        agent = AssistanceAgent(http_client=http_client)
        
        conversation = ConversationModel(response="Test")
        
        # Primera solicitud
        parser1 = ParserModel(parsed_data={
            "request": "Necesito cambiar mi contraseña",
        })
        result1 = agent.handle_turn(conversation, parser1)
        assert result1.action_executed is True
        
        # Segunda solicitud (diferente)
        parser2 = ParserModel(parsed_data={
            "request": "Quiero reportar un error de cobro",  # diferente
        })
        result2 = agent.handle_turn(conversation, parser2)
        assert result2.action_executed is True
        assert len(http_client.calls) == 2


class TestAssistanceAgentPayload:
    """Suite de tests para el payload HTTP de AssistanceAgent."""
    
    def test_build_request_includes_request_field(self):
        """El payload incluye el campo request."""
        agent = AssistanceAgent(http_client=MockHttpClient())
        
        data = {"request": "Tengo una pregunta"}
        
        payload = agent.build_request(data)
        
        assert "request" in payload
        assert payload["request"] == "Tengo una pregunta"
    
    def test_build_request_trims_whitespace(self):
        """El payload trimea espacios del request."""
        agent = AssistanceAgent(http_client=MockHttpClient())
        
        data = {"request": "  Pregunta con espacios  "}
        
        payload = agent.build_request(data)
        
        assert payload["request"] == "Pregunta con espacios"
    
    @pytest.mark.parametrize("request_text", [
        "Necesito ayuda simple",
        "Solicitud muy larga con muchas palabras para describir un problema complejo",
        "123 números 456",
        "Caracteres especiales: @#$%^&*()",
    ])
    def test_build_request_accepts_various_requests(self, request_text):
        """El payload acepta varios tipos de solicitudes válidas."""
        agent = AssistanceAgent(http_client=MockHttpClient())
        
        data = {"request": request_text}
        
        payload = agent.build_request(data)
        
        assert payload["request"] == request_text