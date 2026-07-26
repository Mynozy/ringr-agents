"""
parser.py — Modelo de parser que extrae datos estructurados de conversaciones.

Define ParserModel que simula la extracción de información relevante
(fechas, montos, solicitudes) de conversaciones usando LLM.
"""

from typing import Any, Optional


class ParserModel:
    """
    Simula un parser LLM que extrae datos estructurados de conversaciones.
    
    En un sistema real, esto usaría un modelo de lenguaje para extraer
    información semántica. Aquí devuelve datos pregrabados.
    """
    
    def __init__(self, parsed_data: dict[str, Any]):
        """
        Inicializa el modelo parser con datos pregrabados.
        
        Args:
            parsed_data: Diccionario con los datos parseados.
                Para DebtAgent: {"commitment_date": str | None, "committed_amount": float | None}
                Para AssistanceAgent: {"request": str | None}
        """
        self.parsed_data = parsed_data
    
    def parse_data(self) -> dict[str, Any]:
        """
        Extrae datos estructurados de la conversación.
        
        Returns:
            dict[str, Any]: Datos parseados (estructura depende del caso de uso).
        """
        return self.parsed_data.copy()
    
    @staticmethod
    def validate_schema(data: dict[str, Any], required_keys: set[str]) -> bool:
        """
        Valida que los datos parseados tengan las claves esperadas.
        
        Args:
            data: Datos a validar.
            required_keys: Conjunto de claves que deben estar presentes.
        
        Returns:
            bool: True si todas las required_keys están en data.
        """
        return all(key in data for key in required_keys)