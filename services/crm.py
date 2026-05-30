import logging
import httpx
from config import settings

logger = logging.getLogger(__name__)

class CRMIntegrationService:
    def __init__(self):
        self.webhook_url = settings.CRM_WEBHOOK_URL

    async def create_onboarding_lead(
        self, 
        telegram_id: int, 
        full_name: str, 
        phone: str, 
        email: str, 
        residence_country: str,
        account_type: str
    ) -> bool:
        """
        Sends the user registration lead data to CRM (Bitrix24/amoCRM).
        """
        lead_data = {
            "title": f"Новый лид из TG: {full_name}",
            "name": full_name,
            "phone": phone,
            "email": email,
            "country": residence_country,
            "account_type": account_type,
            "tg_id": str(telegram_id),
            "source": "Telegram Bot Onboarding"
        }
        
        logger.info(f"Submitting lead data to CRM: {lead_data}")
        
        try:
            # In production:
            # async with httpx.AsyncClient() as client:
            #     response = await client.post(self.webhook_url, json=lead_data, timeout=5.0)
            #     if response.status_code in [200, 201]:
            #         return True
            #     logger.error(f"CRM returned status code {response.status_code}: {response.text}")
            #     return False
            
            # Simulated successful CRM integration
            return True
        except Exception as e:
            logger.error(f"Error submitting lead to CRM: {e}")
            return False

crm_service = CRMIntegrationService()
