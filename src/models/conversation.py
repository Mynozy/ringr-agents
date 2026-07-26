"""
conversation.py — Modelo de conversación que simula interacciones de usuario.

Define ConversationModel que representa el estado actual de una conversación
y proporciona métodos para obtener respuestas del usuario.
"""

from typing import Optional


class ConversationModel:
    """
    Simula una conversación con el usuario.
    
    En un sistema real, esto integraría con un LLM para generar respuestas.
    Aquí simplemente devuelve respuestas pregrabadas para testing.
    """
    
    def __init__(self, response: str, history: Optional[list[str]] = None):
        """
        Inicializa el modelo de conversación.
        
        Args:
            response: La respuesta del usuario en este turno.
            history: Historial de la conversación (opcional).
        """
        self.response = response
        self.history = history or []
    
    def answer_user(self) -> str:
        """
        Obtiene la respuesta del usuario.
        
        Returns:
            str: La respuesta del usuario para este turno.
        """
        return self.response
    
    def add_to_history(self, message: str) -> None:
        """
        Añade un mensaje al historial de la conversación.
        
        Args:
            message: El mensaje a añadir.
        """
        self.history.append(message)
    
    def get_history(self) -> list[str]:
        """
        Obtiene el historial completo de la conversación.
        
        Returns:
            list[str]: Historial de mensajes.
        """
        return self.history.copy()