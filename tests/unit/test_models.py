"""
test_models.py — Tests unitarios para modelos base (ConversationModel, ParserModel).

Valida que:
- ConversationModel almacena y devuelve respuestas correctamente
- ParserModel gestiona datos parseados correctamente
- El historial de conversación funciona bien
"""

import pytest
from src.models.conversation import ConversationModel
from src.models.parser import ParserModel


class TestConversationModel:
    """Suite de tests para ConversationModel."""
    
    def test_init_stores_response(self):
        """ConversationModel guarda la respuesta pasada al inicializar."""
        response = "Puedo pagar 500 el 15 de enero"
        model = ConversationModel(response=response)
        
        assert model.response == response
    
    def test_answer_user_returns_response(self):
        """answer_user() devuelve exactamente la respuesta almacenada."""
        response = "Test response"
        model = ConversationModel(response=response)
        
        result = model.answer_user()
        
        assert result == response
    
    def test_init_with_empty_history(self):
        """Si no se pasa history, se inicializa como lista vacía."""
        model = ConversationModel(response="Test")
        
        assert model.history == []
        assert isinstance(model.history, list)
    
    def test_init_with_provided_history(self):
        """Si se pasa history, se almacena correctamente."""
        history = ["Hello", "How are you?"]
        model = ConversationModel(response="Test", history=history)
        
        assert model.history == history
    
    def test_add_to_history(self):
        """add_to_history() agrega un mensaje al historial."""
        model = ConversationModel(response="Test", history=["Mensaje 1"])
        
        model.add_to_history("Mensaje 2")
        
        assert model.history == ["Mensaje 1", "Mensaje 2"]
    
    def test_add_to_history_multiple_calls(self):
        """Múltiples calls a add_to_history() acumulan mensajes."""
        model = ConversationModel(response="Test")
        
        model.add_to_history("Msg 1")
        model.add_to_history("Msg 2")
        model.add_to_history("Msg 3")
        
        assert model.history == ["Msg 1", "Msg 2", "Msg 3"]
    
    def test_get_history_returns_copy(self):
        """get_history() devuelve una copia, no la lista original."""
        original_history = ["Msg 1", "Msg 2"]
        model = ConversationModel(response="Test", history=original_history)
        
        retrieved_history = model.get_history()
        retrieved_history.append("Msg 3")  # Modificar la copia
        
        # La historia original no debe cambiar
        assert model.history == ["Msg 1", "Msg 2"]
        assert retrieved_history == ["Msg 1", "Msg 2", "Msg 3"]


class TestParserModel:
    """Suite de tests para ParserModel."""
    
    def test_init_stores_parsed_data(self):
        """ParserModel almacena los datos parseados."""
        data = {"commitment_date": "2025-01-15", "committed_amount": 500.0}
        model = ParserModel(parsed_data=data)
        
        assert model.parsed_data == data
    
    def test_parse_data_returns_data(self):
        """parse_data() devuelve los datos parseados."""
        data = {"commitment_date": "2025-01-15", "committed_amount": 500.0}
        model = ParserModel(parsed_data=data)
        
        result = model.parse_data()
        
        assert result == data
    
    def test_parse_data_returns_copy(self):
        """parse_data() devuelve una copia, no el dict original."""
        original_data = {"commitment_date": "2025-01-15"}
        model = ParserModel(parsed_data=original_data)
        
        retrieved_data = model.parse_data()
        retrieved_data["new_key"] = "new_value"
        
        # El original no debe cambiar
        assert model.parsed_data == {"commitment_date": "2025-01-15"}
        assert "new_key" not in model.parsed_data
    
    def test_parse_data_with_none_values(self):
        """parse_data() maneja correctamente valores None."""
        data = {"commitment_date": None, "committed_amount": None}
        model = ParserModel(parsed_data=data)
        
        result = model.parse_data()
        
        assert result["commitment_date"] is None
        assert result["committed_amount"] is None
    
    def test_validate_schema_all_keys_present(self):
        """validate_schema() retorna True si todas las claves están presentes."""
        data = {"a": 1, "b": 2, "c": 3}
        required = {"a", "b", "c"}
        
        result = ParserModel.validate_schema(data, required)
        
        assert result is True
    
    def test_validate_schema_missing_key(self):
        """validate_schema() retorna False si falta una clave."""
        data = {"a": 1, "b": 2}
        required = {"a", "b", "c"}
        
        result = ParserModel.validate_schema(data, required)
        
        assert result is False
    
    def test_validate_schema_extra_keys_ignored(self):
        """validate_schema() ignora claves extra en data."""
        data = {"a": 1, "b": 2, "extra": "ignored"}
        required = {"a", "b"}
        
        result = ParserModel.validate_schema(data, required)
        
        assert result is True
    
    @pytest.mark.parametrize("required,expected", [
        (set(), True),  # Sin requisitos = True
        ({"a"}, True),  # Un requisito presente
        ({"x", "y"}, False),  # Requisitos no presentes
    ])
    def test_validate_schema_parametrized(self, required, expected):
        """validate_schema() con múltiples casos de requisitos."""
        data = {"a": 1, "b": 2}
        
        result = ParserModel.validate_schema(data, required)
        
        assert result is expected


class TestModelsIntegration:
    """Tests de integración entre modelos."""
    
    def test_conversation_and_parser_together(self, conversation_model, parser_model_debt):
        """ConversationModel y ParserModel trabajan juntos correctamente."""
        # El usuario responde algo
        user_response = conversation_model.answer_user()
        assert isinstance(user_response, str)
        
        # El parser extrae datos de esa respuesta
        parsed_data = parser_model_debt.parse_data()
        assert isinstance(parsed_data, dict)
        assert "commitment_date" in parsed_data
        assert "committed_amount" in parsed_data
    
    def test_using_fixtures(self, conversation_model, parser_model_debt):
        """Los fixtures funcionan correctamente en tests."""
        assert conversation_model.answer_user() == "Puedo pagar 500 el 15 de enero"
        assert parser_model_debt.parse_data()["committed_amount"] == 500.0