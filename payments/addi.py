import requests
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

class AddiGateway:
    """
    Integración con Addi.
    Doc: https://developers.addi.com/
    """
    BASE_URL = "https://api.addi.com/v1" # Cambiar a sandbox si es necesario

    @classmethod
    def crear_pago(cls, order):
        if not settings.ADDI_API_KEY:
            logger.warning("Addi no configurado. Faltan variables de entorno.")
            return {"error": "Addi no está disponible en este momento."}

        headers = {
            "Authorization": f"Bearer {settings.ADDI_API_KEY}",
            "Content-Type": "application/json"
        }
        
        # Estructura de payload según la documentación de Addi
        payload = {
            "amount": float(order.total_amount),
            "currency": "COP",
            "client": {
                "name": order.first_name,
                "last_name": order.last_name,
                "email": order.email,
                "phone": order.phone
            },
            "order_id": str(order.id),
            "redirect_url": f"{settings.SITE_URL}/pagos/addi/retorno/"
        }

        try:
            response = requests.post(f"{cls.BASE_URL}/transactions", json=payload, headers=headers, timeout=10)
            if response.status_code in [200, 201]:
                return response.json()
            else:
                logger.error(f"Error Addi: {response.text}")
                return {"error": "No se pudo iniciar el pago con Addi."}
        except Exception as e:
            logger.error(f"Excepción Addi: {e}")
            return {"error": "Error de conexión con Addi."}

    @classmethod
    def verificar_estado(cls, transaction_id):
        if not settings.ADDI_API_KEY:
            return None
        headers = {"Authorization": f"Bearer {settings.ADDI_API_KEY}"}
        try:
            response = requests.get(f"{cls.BASE_URL}/transactions/{transaction_id}", headers=headers, timeout=10)
            return response.json() if response.status_code == 200 else None
        except Exception:
            return None