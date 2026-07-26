# Ringr Agents — Conversational Agents Framework

Un framework escalable y testeable para construir agentes conversacionales que procesan interacciones de usuario, extraen datos estructurados, y ejecutan acciones via APIs.

**Status:** ✅ Production-ready architecture (78 tests passing)

## Tabla de contenidos

- [Descripción](#descripción)
- [Arquitectura](#arquitectura)
- [Decisiones de diseño](#decisiones-de-diseño)
- [Agentes implementados](#agentes-implementados)
- [Instalación](#instalación)
- [Testing](#testing)
- [Cómo agregar un nuevo agente](#cómo-agregar-un-nuevo-agente)

---

## Descripción

Este proyecto implementa una arquitectura de agentes conversacionales para Ringr.ai. Cada agente:

1. **Obtiene** la respuesta del usuario (via ConversationModel)
2. **Parsea** datos relevantes (via ParserModel)
3. **Valida** los datos según reglas de negocio (via Pydantic)
4. **Decide** si ejecutar una acción (basado en lógica específica)
5. **Ejecuta** la acción via HTTP (con mocks para testing)
6. **Previene duplicados** comparando datos del turno actual vs anterior

El framework está diseñado para ser extensible, robusto y completamente testeado.

---

## Arquitectura

### Estructura de carpetas

```
src/
├── models/
│   ├── conversation.py  (Simulación de conversación)
│   ├── parser.py        (Extracción de datos)
│   └── request.py       (Payloads HTTP validados)
├── agents/
│   ├── base.py          (Clase abstracta Agent)
│   ├── debt.py          (DebtAgent)
│   └── assistance.py    (AssistanceAgent)
└── utils/
    └── http.py          (Cliente HTTP mock)

tests/
├── unit/
│   ├── test_models.py
│   ├── test_agents.py
│   ├── test_debt_agent.py
│   └── test_assistance_agent.py
└── conftest.py
```

### Flujo de un turno (handle_turn)

```
1. ConversationModel obtiene respuesta del usuario
2. ParserModel extrae datos estructurados
3. Agent valida datos
4. Agent decide si ejecutar acción
5. Si sí, detecta si es duplicado
6. Si no es duplicado, construye request y ejecuta POST
7. Retorna TurnResult
```

---

## Decisiones de diseño

### 1. Clase abstracta Agent

**Problema:** Cada agente comparte el mismo flujo genérico.

**Solución:** Clase base `Agent` implementa `handle_turn()` y deja que subclases definan el comportamiento específico.

**Ventajas:**
- No se repite código
- Fácil agregar nuevos agentes (4 métodos abstractos)
- Tests genéricos aplican a todos

### 2. Duplicate detection via dict comparison

**Problema:** Prevenir que el usuario registre la misma acción dos veces.

**Solución:** Guardar datos del último turno ejecutado. Si siguiente turno tiene mismos datos, bloquear.

**Por qué?** Más robusto que timestamps. El usuario podría legítimamente querer registrar dos acciones con segundos de diferencia.

### 3. Pydantic para validar payloads

**Ventajas:**
- Validación declarativa
- Errores descriptivos
- Type hints automáticos
- Generación de JSON limpia

### 4. MockHttpClient en lugar de requests reales

**Ventajas:**
- Tests rápidos y aislados
- Podemos hacer assertions en calls capturadas
- Fácil cambiar a cliente HTTP real en producción

### 5. ConversationModel y ParserModel como mocks

**Por qué?** LLMs reales serían lentos y flaky en tests.

**En producción:** Reemplazar con llamadas reales a OpenAI, Claude, etc.

### 6. SOLID principles

- **Single Responsibility:** Cada clase tiene 1 razón para cambiar
- **Open/Closed:** Abierto a extensión (nuevos agentes), cerrado a modificación
- **Liskov Substitution:** Cualquier agente hereda y es sustituible
- **Dependency Injection:** http_client inyectado, no hardcodeado

---

## Agentes implementados

### DebtAgent

Registra compromisos de pago.

Parsea: commitment_date (YYYY-MM-DD) + committed_amount (float > 0)

Ejecuta: POST https://api.ringr.debt/v1/commitment

```python
agent = DebtAgent(http_client=http_client)
result = agent.handle_turn(conversation, parser)
```

### AssistanceAgent

Registra solicitudes de soporte.

Parsea: request (string no vacío)

Ejecuta: POST https://api.ringr.assistance/v1/request

```python
agent = AssistanceAgent(http_client=http_client)
result = agent.handle_turn(conversation, parser)
```

---

## Instalación

### Requisitos

- Python 3.9+
- pip

### Pasos

1. Clonar el repo:
```bash
git clone <repo-url>
cd ringr-agents
```

2. Crear entorno virtual:
```bash
python3 -m venv venv
source venv/bin/activate
```

3. Instalar dependencias:
```bash
pip install -e ".[dev]"
```

---

## Testing

### Ejecutar todos los tests

```bash
pytest tests/ -v
```

Esperado: 78 passed

### Ejecutar tests por módulo

```bash
pytest tests/unit/test_agents.py -v
pytest tests/unit/test_debt_agent.py -v
pytest tests/unit/test_assistance_agent.py -v
```

### Fixtures disponibles (en conftest.py)

- conversation_model() — ConversationModel básico
- parser_model_debt() — Datos de deuda parseados
- parser_model_assistance() — Datos de asistencia parseados
- parser_model_empty() — Datos vacíos
- mock_http_client() — Cliente HTTP mock

---

## Cómo agregar un nuevo agente

### Paso 1: Crear la clase

```python
# src/agents/booking.py
from src.agents.base import Agent

class BookingAgent(Agent):
    def __init__(self, http_client):
        super().__init__(http_client=http_client, agent_name="BookingAgent")
    
    def validate_parsed_data(self, data):
        required_keys = {"booking_date", "service_type"}
        if not all(key in data for key in required_keys):
            raise ValueError(f"Missing keys: {required_keys}")
    
    def should_execute_action(self, data):
        return (data.get("booking_date") is not None and 
                data.get("service_type") is not None)
    
    def build_request(self, data):
        return {
            "booking_date": data["booking_date"],
            "service_type": data["service_type"],
        }
    
    def get_endpoint(self):
        return "https://api.ringr.booking/v1/reserve"
```

### Paso 2: Escribir tests

```python
# tests/unit/test_booking_agent.py
def test_should_execute_when_both_fields_present():
    agent = BookingAgent(http_client=mock_http_client)
    data = {"booking_date": "2025-01-15", "service_type": "haircut"}
    assert agent.should_execute_action(data) is True
```

### Paso 3: Integrar en __init__.py

```python
from src.agents.booking import BookingAgent

__all__ = [
    "Agent",
    "TurnResult",
    "DebtAgent",
    "AssistanceAgent",
    "BookingAgent",
]
```

---

## Convenciones del código

### Type hints

Siempre usar type hints:

```python
def build_request(self, data: dict[str, Any]) -> dict[str, Any]:
    ...
```

### Docstrings

Usar formato Google-style:

```python
def some_method(self, param1: str, param2: int) -> bool:
    """
    Breve descripción.
    
    Descripción más detallada si es necesario.
    
    Args:
        param1: Descripción.
        param2: Descripción.
    
    Returns:
        bool: Descripción del return.
    
    Raises:
        ValueError: Cuándo se levanta.
    """
    pass
```

### Testing

- Nombres descriptivos: test_handle_turn_executes_action_when_both_fields_present
- Un assertion principal por test
- Usar fixtures de conftest.py
- Usar pytest.mark.parametrize para casos múltiples

---

## Estadísticas

| Métrica | Valor |
|---------|-------|
| Tests | 78 |
| Agentes | 2 |
| Lineas de código | ~1200 |
| Lineas de tests | ~1600 |
| Cobertura | ~100% |

---

## Learnings aplicados

- OOP: Herencia, métodos abstractos, polimorfismo
- SOLID: Single responsibility, dependency injection
- Testing: Fixtures, mocks, parametrized tests
- Pydantic: Validación declarativa, custom validators
- Python: Type hints, dataclasses, ABC module
- Clean code: Naming, docstrings, estructura

---

Autor: Mynor Hernandez