"""
test_debt_agent.py — Tests unitarios para DebtAgent.

Valida:
- Validación de commitment_date y committed_amount
- Ejecución condicional (ambos presentes)
- Duplicate detection
- Headers y payload correctos
- Edge cases (montos negativos, fechas inválidas, etc)
"""

import pytest
from datetime import datetime

from src.agents.debt import DebtAgent
from src.models.conversation import ConversationModel
from src.models.parser import ParserModel
from src.utils.http import MockHttpClient


class TestDebtAgentValidation:
    """Suite de tests para validación de DebtAgent."""
    
    def test_validate_raises_error_missing_commitment_date_key(self):
        """Levanta error si falta clave commitment_date."""
        agent = DebtAgent(http_client=MockHttpClient())
        
        data = {"committed_amount": 500.0}
        
        with pytest.raises(ValueError, match="Missing required keys"):
            agent.validate_parsed_data(data)
    
    def test_validate_raises_error_missing_committed_amount_key(self):
        """Levanta error si falta clave committed_amount."""
        agent = DebtAgent(http_client=MockHttpClient())
        
        data = {"commitment_date": "2025-01-15"}
        
        with pytest.raises(ValueError, match="Missing required keys"):
            agent.validate_parsed_data(data)
    
    def test_validate_accepts_none_values(self):
        """No levanta error si ambas claves existen pero son None."""
        agent = DebtAgent(http_client=MockHttpClient())
        
        data = {"commitment_date": None, "committed_amount": None}
        
        # No debe lanzar excepción
        agent.validate_parsed_data(data)
    
    def test_validate_raises_error_commitment_date_invalid_format(self):
        """Levanta error si commitment_date no está en YYYY-MM-DD."""
        agent = DebtAgent(http_client=MockHttpClient())
        
        data = {
            "commitment_date": "15-01-2025",  # formato incorrecto
            "committed_amount": 500.0,
        }
        
        with pytest.raises(ValueError, match="YYYY-MM-DD format"):
            agent.validate_parsed_data(data)
    
    def test_validate_accepts_valid_date_format(self):
        """Acepta fecha en formato YYYY-MM-DD correcto."""
        agent = DebtAgent(http_client=MockHttpClient())
        
        data = {
            "commitment_date": "2025-01-15",
            "committed_amount": 500.0,
        }
        
        # No debe lanzar excepción
        agent.validate_parsed_data(data)
    
    def test_validate_raises_error_commitment_amount_not_number(self):
        """Levanta error si committed_amount no es número."""
        agent = DebtAgent(http_client=MockHttpClient())
        
        data = {
            "commitment_date": "2025-01-15",
            "committed_amount": "500",  # string, no float
        }
        
        with pytest.raises(ValueError, match="committed_amount must be int/float"):
            agent.validate_parsed_data(data)
    
    def test_validate_raises_error_negative_amount(self):
        """Levanta error si committed_amount es negativo."""
        agent = DebtAgent(http_client=MockHttpClient())
        
        data = {
            "commitment_date": "2025-01-15",
            "committed_amount": -500.0,
        }
        
        with pytest.raises(ValueError, match="must be > 0"):
            agent.validate_parsed_data(data)
    
    def test_validate_raises_error_zero_amount(self):
        """Levanta error si committed_amount es cero."""
        agent = DebtAgent(http_client=MockHttpClient())
        
        data = {
            "commitment_date": "2025-01-15",
            "committed_amount": 0.0,
        }
        
        with pytest.raises(ValueError, match="must be > 0"):
            agent.validate_parsed_data(data)
    
    def test_validate_accepts_positive_amount(self):
        """Acepta committed_amount positivo."""
        agent = DebtAgent(http_client=MockHttpClient())
        
        data = {
            "commitment_date": "2025-01-15",
            "committed_amount": 0.01,  # cantidad pequeña pero válida
        }
        
        agent.validate_parsed_data(data)
    
    def test_validate_commitment_date_type_must_be_str(self):
        """Levanta error si commitment_date no es string."""
        agent = DebtAgent(http_client=MockHttpClient())
        
        data = {
            "commitment_date": 20250115,  # integer, no string
            "committed_amount": 500.0,
        }
        
        with pytest.raises(ValueError, match="commitment_date must be str"):
            agent.validate_parsed_data(data)


class TestDebtAgentShouldExecuteAction:
    """Suite de tests para lógica de should_execute_action."""
    
    def test_should_execute_when_both_fields_present(self):
        """Ejecutar si ambos campos presentes (no None)."""
        agent = DebtAgent(http_client=MockHttpClient())
        
        data = {
            "commitment_date": "2025-01-15",
            "committed_amount": 500.0,
        }
        
        assert agent.should_execute_action(data) is True
    
    def test_should_not_execute_when_commitment_date_missing(self):
        """No ejecutar si commitment_date es None."""
        agent = DebtAgent(http_client=MockHttpClient())
        
        data = {
            "commitment_date": None,
            "committed_amount": 500.0,
        }
        
        assert agent.should_execute_action(data) is False
    
    def test_should_not_execute_when_committed_amount_missing(self):
        """No ejecutar si committed_amount es None."""
        agent = DebtAgent(http_client=MockHttpClient())
        
        data = {
            "commitment_date": "2025-01-15",
            "committed_amount": None,
        }
        
        assert agent.should_execute_action(data) is False
    
    def test_should_not_execute_when_both_missing(self):
        """No ejecutar si ambos campos son None."""
        agent = DebtAgent(http_client=MockHttpClient())
        
        data = {
            "commitment_date": None,
            "committed_amount": None,
        }
        
        assert agent.should_execute_action(data) is False


class TestDebtAgentHandleTurn:
    """Suite de tests para handle_turn() de DebtAgent."""
    
    def test_handle_turn_executes_debt_commitment_with_valid_data(self):
        """Happy path: DebtAgent ejecuta POST correctamente."""
        http_client = MockHttpClient()
        agent = DebtAgent(http_client=http_client)
        
        conversation = ConversationModel(response="Puedo pagar 500 el 15 de enero")
        parser = ParserModel(parsed_data={
            "commitment_date": "2025-01-15",
            "committed_amount": 500.0,
        })
        
        result = agent.handle_turn(conversation, parser)
        
        assert result.action_executed is True
        
        # Verificar que se hizo la call HTTP
        call = http_client.get_last_call()
        assert call["url"] == "https://api.ringr.debt/v1/commitment"
        assert call["body"]["commitment_date"] == "2025-01-15"
        assert call["body"]["committed_amount"] == 500.0
    
    def test_handle_turn_skips_execution_with_invalid_date(self):
        """No ejecuta si la fecha es inválida."""
        http_client = MockHttpClient()
        agent = DebtAgent(http_client=http_client)
        
        conversation = ConversationModel(response="Test")
        parser = ParserModel(parsed_data={
            "commitment_date": "invalid-date",
            "committed_amount": 500.0,
        })
        
        result = agent.handle_turn(conversation, parser)
        
        assert result.action_executed is False
        assert "Validación fallida" in result.response
        assert len(http_client.calls) == 0
    
    def test_handle_turn_skips_execution_with_negative_amount(self):
        """No ejecuta si el monto es negativo."""
        http_client = MockHttpClient()
        agent = DebtAgent(http_client=http_client)
        
        conversation = ConversationModel(response="Test")
        parser = ParserModel(parsed_data={
            "commitment_date": "2025-01-15",
            "committed_amount": -100.0,
        })
        
        result = agent.handle_turn(conversation, parser)
        
        assert result.action_executed is False
        assert len(http_client.calls) == 0
    
    def test_handle_turn_duplicate_detection_prevents_duplicate_commitment(self):
        """Duplicate detection: no registra mismo compromiso dos veces."""
        http_client = MockHttpClient()
        agent = DebtAgent(http_client=http_client)
        
        conversation = ConversationModel(response="Test")
        data = {
            "commitment_date": "2025-01-15",
            "committed_amount": 500.0,
        }
        parser = ParserModel(parsed_data=data)
        
        # Primer turno
        result1 = agent.handle_turn(conversation, parser)
        assert result1.action_executed is True
        assert len(http_client.calls) == 1
        
        # Segundo turno con mismos datos
        result2 = agent.handle_turn(conversation, parser)
        assert result2.action_executed is False
        assert "duplicada" in result2.response
        assert len(http_client.calls) == 1  # No aumentó
    
    def test_handle_turn_allows_different_commitments(self):
        """Si el monto o fecha cambian, se permite ejecutar de nuevo."""
        http_client = MockHttpClient()
        agent = DebtAgent(http_client=http_client)
        
        conversation = ConversationModel(response="Test")
        
        # Primer compromiso
        parser1 = ParserModel(parsed_data={
            "commitment_date": "2025-01-15",
            "committed_amount": 500.0,
        })
        result1 = agent.handle_turn(conversation, parser1)
        assert result1.action_executed is True
        
        # Segundo compromiso (monto diferente)
        parser2 = ParserModel(parsed_data={
            "commitment_date": "2025-01-15",
            "committed_amount": 1000.0,  # diferente
        })
        result2 = agent.handle_turn(conversation, parser2)
        assert result2.action_executed is True
        assert len(http_client.calls) == 2


class TestDebtAgentPayload:
    """Suite de tests para el payload HTTP de DebtAgent."""
    
    def test_build_request_includes_both_fields(self):
        """El payload incluye commitment_date y committed_amount."""
        agent = DebtAgent(http_client=MockHttpClient())
        
        data = {
            "commitment_date": "2025-01-15",
            "committed_amount": 500.5,
        }
        
        payload = agent.build_request(data)
        
        assert "commitment_date" in payload
        assert "committed_amount" in payload
        assert payload["commitment_date"] == "2025-01-15"
        assert payload["committed_amount"] == 500.5
    
    @pytest.mark.parametrize("amount", [1.0, 100.0, 999999.99])
    def test_build_request_accepts_various_amounts(self, amount):
        """El payload acepta varios montos válidos."""
        agent = DebtAgent(http_client=MockHttpClient())
        
        data = {
            "commitment_date": "2025-01-15",
            "committed_amount": amount,
        }
        
        payload = agent.build_request(data)
        
        assert payload["committed_amount"] == amount