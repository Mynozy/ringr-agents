"""
agents — Paquete con implementaciones de agentes conversacionales.
"""

from src.agents.base import Agent, TurnResult
from src.agents.debt import DebtAgent
from src.agents.assistance import AssistanceAgent

__all__ = [
    "Agent",
    "TurnResult",
    "DebtAgent",
    "AssistanceAgent",
]