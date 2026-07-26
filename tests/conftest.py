"""
conftest.py — Fixtures compartidas para todos los tests.

Las fixtures definidas aquí están disponibles en cualquier test file
simplemente pasándolas como parámetro a la función de test.
"""

import pytest
from unittest.mock import Mock

from src.models.conversation import ConversationModel
from src.models.parser import ParserModel


@pytest.fixture
def conversation_model():
    """
    Fixture: ConversationModel basic para tests.
    
    Devuelve un ConversationModel con una respuesta pregrabada.
    """
    return ConversationModel(response="Puedo pagar 500 el 15 de enero")


@pytest.fixture
def parser_model_debt():
    """
    Fixture: ParserModel con datos de deuda parseados.
    
    Simula que el parser extrajo exitosamente fecha y monto.
    """
    return ParserModel(parsed_data={
        "commitment_date": "2025-01-15",
        "committed_amount": 500.0
    })


@pytest.fixture
def parser_model_assistance():
    """
    Fixture: ParserModel con datos de asistencia parseados.
    
    Simula que el parser extrajo una solicitud del usuario.
    """
    return ParserModel(parsed_data={
        "request": "Quiero reportar un problema con mi factura"
    })


@pytest.fixture
def parser_model_empty():
    """
    Fixture: ParserModel sin datos (todos None).
    
    Simula un turno donde el parser no encontró nada relevante.
    """
    return ParserModel(parsed_data={
        "commitment_date": None,
        "committed_amount": None,
        "request": None,
    })


@pytest.fixture
def mock_http_client():
    """
    Fixture: Mock del cliente HTTP.
    
    Simula un cliente HTTP que captura calls sin ejecutarlas realmente.
    Lo usaremos en tests de agentes.
    """
    return Mock()

@pytest.fixture
def mock_http_client():
    """
    Fixture: Mock del cliente HTTP para tests de agentes.
    
    Captura llamadas sin ejecutarlas realmente.
    """
    from src.utils.http import MockHttpClient
    return MockHttpClient()