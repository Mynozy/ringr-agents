"""
http.py — Cliente HTTP simulado para testing.

Define HttpClient que captura requests sin ejecutarlas realmente.
Usado por los agentes para ejecutar acciones.
"""

from abc import ABC, abstractmethod
from typing import Any, Optional


class HttpClient(ABC):
    """
    Interfaz abstracta para cliente HTTP.
    
    Permite que los agentes ejecuten requests sin acoplarse a una
    implementación específica (real o mock).
    """
    
    @abstractmethod
    def post(
        self,
        url: str,
        headers: dict[str, str],
        body: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Ejecuta un POST HTTP.
        
        Args:
            url: URL del endpoint.
            headers: Headers HTTP.
            body: Payload JSON.
        
        Returns:
            dict[str, Any]: Response body (simulado: {"status": "ok"}).
        """
        pass


class MockHttpClient(HttpClient):
    """
    Cliente HTTP mock que captura requests sin ejecutarlas.
    
    Usado para testing. Registra todas las llamadas para assertions.
    """
    
    def __init__(self):
        """Inicializa el cliente mock."""
        self.calls: list[dict[str, Any]] = []
    
    def post(
        self,
        url: str,
        headers: dict[str, str],
        body: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Registra un POST y retorna una respuesta simulada.
        
        Args:
            url: URL del endpoint.
            headers: Headers HTTP.
            body: Payload JSON.
        
        Returns:
            dict[str, Any]: Respuesta simulada {"status_code": 200, "body": {}}.
        """
        # Registrar la call
        self.calls.append({
            "method": "POST",
            "url": url,
            "headers": headers,
            "body": body,
        })
        
        # Retornar respuesta simulada exitosa
        return {
            "status_code": 200,
            "body": {},
        }
    
    def get_last_call(self) -> Optional[dict[str, Any]]:
        """
        Retorna la última llamada registrada.
        
        Returns:
            dict o None: Última call si existe.
        """
        return self.calls[-1] if self.calls else None
    
    def get_all_calls(self) -> list[dict[str, Any]]:
        """
        Retorna todas las llamadas registradas.
        
        Returns:
            list: Todas las calls.
        """
        return self.calls.copy()
    
    def clear(self) -> None:
        """Limpia el registro de calls (útil entre tests)."""
        self.calls.clear()