import requests
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

class SistecreditoGateway:
    """
    Integración con Sistecrédito.
    Doc: https://developers.sistecredito.com/
    """
    BASE_URL = "https://api.sistecredito.com/v1" # Cambiar a sandbox si es necesario

    @classmethod
    def crear_pago(cls, order):
        if not settings.SISTECREDITO_API_KEY:
            logger.warning("Sistecrédito no configurado.")
            return {"error": "Sistecrédito no está disponible en este momento."}

        headers = {
            "X-Api-Key": settings.SISTECREDITO_API_KEY,
            "Content-Type": "application/json"
        }
        
        payload = {
            "total": float(order.total_amount),
            "orderId": str(order.id),
            "customer": {
                "document": order.document_number,
                "name": order.first_name,
                "lastName": order.last_name,
                "email": order.email
            },
            "callbackUrl": f"{settings.SITE_URL}/pagos/sistecredito/retorno/"
        }

        try:
            response = requests.post(f"{cls.BASE_URL}/payments", json=payload, headers=headers, timeout=10)
            if response.status_code in [200, 201]:
                return response.json()
            else:
                logger.error(f"Error Sistecredito: {response.text}")
                return {"error": "No se pudo iniciar el pago con Sistecrédito."}
        except Exception as e:
            logger.error(f"Excepción Sistecredito: {e}")
            return {"error": "Error de conexión con Sistecrédito."}