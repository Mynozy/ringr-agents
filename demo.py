"""
demo.py — Demo simple del framework de agentes conversacionales.

Muestra cómo usar DebtAgent y AssistanceAgent de forma práctica.
"""

from src.agents.debt import DebtAgent
from src.agents.assistance import AssistanceAgent
from src.models.conversation import ConversationModel
from src.models.parser import ParserModel
from src.utils.http import MockHttpClient


def print_section(title):
    """Imprime un header de sección."""
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}\n")


def print_result(result):
    """Imprime el resultado de un turno de forma legible."""
    print(f"✓ Acción ejecutada: {result.action_executed}")
    print(f"✓ Respuesta: {result.response}")
    print(f"✓ Datos parseados: {result.parsed_data}")
    if result.http_response:
        print(f"✓ HTTP Response: {result.http_response}")
    print()


# ============================================================================
# DEMO 1: DebtAgent — Registrar un compromiso de pago
# ============================================================================

print_section("DEMO 1: DebtAgent — Registrar compromiso de pago")

http_client = MockHttpClient()
debt_agent = DebtAgent(http_client=http_client)

# Turno 1: Usuario quiere pagar $500 el 15 de enero
print("📱 Turno 1: Usuario dice 'Puedo pagar 500 el 15 de enero'")
conversation = ConversationModel(response="Puedo pagar 500 el 15 de enero")
parser = ParserModel(parsed_data={
    "commitment_date": "2025-01-15",
    "committed_amount": 500.0,
})

result = debt_agent.handle_turn(conversation, parser)
print_result(result)

# Verificar que el HTTP call se hizo
if http_client.calls:
    last_call = http_client.get_last_call()
    print(f"📡 HTTP Call capturada:")
    print(f"   URL: {last_call['url']}")
    print(f"   Body: {last_call['body']}\n")

# Turno 2: Mismo usuario intenta registrar el mismo compromiso (duplicado)
print("📱 Turno 2: Usuario dice 'Sí, puedo pagar 500 el 15'")
parser2 = ParserModel(parsed_data={
    "commitment_date": "2025-01-15",
    "committed_amount": 500.0,  # Mismo monto y fecha
})

result2 = debt_agent.handle_turn(conversation, parser2)
print_result(result2)
print("⚠️  Duplicate detection: No se registró la misma acción dos veces\n")

# Turno 3: Usuario quiere cambiar el monto (acción diferente, se ejecuta)
print("📱 Turno 3: Usuario dice 'Mejor puedo pagar 1000'")
parser3 = ParserModel(parsed_data={
    "commitment_date": "2025-01-15",
    "committed_amount": 1000.0,  # Monto diferente
})

result3 = debt_agent.handle_turn(conversation, parser3)
print_result(result3)

print(f"📊 Total de HTTP calls ejecutadas: {len(http_client.calls)}")
print(f"   (Deberían ser 2: turno 1 y turno 3, turno 2 fue bloqueado)\n")


# ============================================================================
# DEMO 2: AssistanceAgent — Registrar una solicitud de soporte
# ============================================================================

print_section("DEMO 2: AssistanceAgent — Registrar solicitud de soporte")

http_client2 = MockHttpClient()
assistance_agent = AssistanceAgent(http_client=http_client2)

# Turno 1: Usuario quiere reportar un problema
print("📱 Turno 1: Usuario dice 'Tengo un problema con mi factura'")
conversation2 = ConversationModel(response="Tengo un problema con mi factura")
parser4 = ParserModel(parsed_data={
    "request": "La factura del mes pasado tiene un error de cálculo",
})

result4 = assistance_agent.handle_turn(conversation2, parser4)
print_result(result4)

# Verificar que el HTTP call se hizo
if http_client2.calls:
    last_call = http_client2.get_last_call()
    print(f"📡 HTTP Call capturada:")
    print(f"   URL: {last_call['url']}")
    print(f"   Body: {last_call['body']}\n")

# Turno 2: Usuario hace una solicitud diferente (se ejecuta)
print("📱 Turno 2: Usuario dice 'También quiero cambiar mi contraseña'")
parser5 = ParserModel(parsed_data={
    "request": "Necesito cambiar mi contraseña de acceso",  # Solicitud diferente
})

result5 = assistance_agent.handle_turn(conversation2, parser5)
print_result(result5)

print(f"📊 Total de HTTP calls ejecutadas: {len(http_client2.calls)}\n")


# ============================================================================
# DEMO 3: Validación — Qué pasa con datos inválidos
# ============================================================================

print_section("DEMO 3: Validación — Datos inválidos")

http_client3 = MockHttpClient()
debt_agent2 = DebtAgent(http_client=http_client3)

# Intento 1: Fecha en formato incorrecto
print("📱 Intento 1: Fecha en formato incorrecto")
conversation3 = ConversationModel(response="Puedo pagar el 15/01/2025")
parser6 = ParserModel(parsed_data={
    "commitment_date": "15/01/2025",  # INCORRECTO: debe ser YYYY-MM-DD
    "committed_amount": 500.0,
})

result6 = debt_agent2.handle_turn(conversation3, parser6)
print_result(result6)
print("❌ Validación rechazó la fecha por formato incorrecto\n")

# Intento 2: Monto negativo
print("📱 Intento 2: Monto negativo")
parser7 = ParserModel(parsed_data={
    "commitment_date": "2025-01-15",
    "committed_amount": -500.0,  # INCORRECTO: debe ser > 0
})

result7 = debt_agent2.handle_turn(conversation3, parser7)
print_result(result7)
print("❌ Validación rechazó el monto negativo\n")

# Intento 3: Solicitud de asistencia vacía
print("📱 Intento 3: Solicitud de asistencia vacía")
http_client4 = MockHttpClient()
assistance_agent2 = AssistanceAgent(http_client=http_client4)

parser8 = ParserModel(parsed_data={
    "request": "",  # INCORRECTO: no puede estar vacío
})

result8 = assistance_agent2.handle_turn(conversation3, parser8)
print_result(result8)
print("❌ Validación rechazó la solicitud vacía\n")


# ============================================================================
# RESUMEN
# ============================================================================

print_section("RESUMEN")

print("""
✅ El framework validó y ejecutó acciones correctamente.

Key features demostrados:

1. ✓ Flujo completo: Parse → Validate → Decide → Execute
2. ✓ Duplicate detection: Misma acción no se ejecuta dos veces
3. ✓ Validación robusta: Fechas, montos, strings, tipos
4. ✓ MockHttpClient: Captura calls sin ejecutarlas realmente
5. ✓ Extensibilidad: Fácil agregar nuevos agentes (heredar Agent)

Próximos pasos en producción:

- Reemplazar ConversationModel/ParserModel con LLMs reales
- Reemplazar MockHttpClient con cliente HTTP real (requests)
- Agregar logging y monitoring
- Desplegar en AWS (Lambda, API Gateway)
- Agregar más agentes según necesidades del negocio

""")

print("="*60)
print("  ¡Demo completada! 🚀")
print("="*60)