"""
Integracion con Sistecredito (credito de consumo para muebles).

A diferencia de Wompi, Sistecredito normalmente no es un pago inmediato:
el cliente hace una solicitud de credito que un asesor comercial debe
gestionar. Este modulo deja el punto de extension listo para cuando se
tengan las credenciales/API reales del convenio comercial.
"""

from django.conf import settings


def submit_credit_request(order) -> dict:
    """
    Punto de extension: aqui se llamaria a la API de Sistecredito con los
    datos del cliente y el pedido. Mientras no se tenga el convenio y las
    credenciales reales, el pedido queda en estado pendiente y el equipo
    comercial (Daniel Mendez / Eliana Ayala) contacta al cliente
    manualmente para tramitar el credito.
    """
    if not settings.SISTECREDITO_API_KEY:
        return {"status": "manual_followup_required", "order_id": order.id}

    # TODO: reemplazar por la llamada real a la API de Sistecredito
    # cuando se tenga el convenio comercial firmado y las credenciales.
    raise NotImplementedError("Integracion real de Sistecredito pendiente de credenciales.")
