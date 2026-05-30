import random
import logging
from typing import Dict, Any, List, Optional
import httpx
from config import settings

logger = logging.getLogger(__name__)

class BrokerAPIError(Exception):
    """Custom exception representing broker API issues (downtime, timeouts)."""
    pass

class BrokerAPIClient:
    def __init__(self):
        self.api_url = settings.BROKER_API_URL
        self.api_key = settings.BROKER_API_KEY
        # In a real app, you would initialize an httpx.AsyncClient() here
        # self.client = httpx.AsyncClient(base_url=self.api_url, headers={"Authorization": f"Bearer {self.api_key}"})
        
        # In-memory mock database of broker accounts
        self._mock_accounts = {
            "+79998887766": {
                "client_id": "client_100204",
                "accounts": [
                    {"account_number": "1002041", "account_type": "Real Retail", "balance": 15430.50, "equity": 15720.00, "free_margin": 12340.00},
                    {"account_number": "2002041", "account_type": "Demo", "balance": 50000.00, "equity": 50000.00, "free_margin": 50000.00}
                ],
                "positions": [
                    {"symbol": "EURUSD", "type": "BUY", "volume": 0.5, "open_price": 1.0850, "current_price": 1.0895, "pnl": 225.00},
                    {"symbol": "XAUUSD", "type": "SELL", "volume": 0.1, "open_price": 2350.00, "current_price": 2345.50, "pnl": 45.00}
                ],
                "history": [
                    {"ticket": "50431", "symbol": "BTCUSD", "type": "BUY", "volume": 0.05, "pnl": 120.00, "close_time": "2026-05-29 14:22:00"},
                    {"ticket": "50412", "symbol": "EURUSD", "type": "SELL", "volume": 0.5, "pnl": -85.00, "close_time": "2026-05-28 10:15:00"}
                ]
            }
        }
        
        # Temp store for generated 2FA codes: phone -> (code, expires_at/timestamp)
        self._active_2fa_codes: Dict[str, str] = {}

    async def verify_phone_exists(self, phone: str) -> bool:
        """Checks if the client phone number is registered with the broker."""
        try:
            # Normalize phone (remove whitespace, +, etc)
            clean_phone = "".join(filter(str.isdigit, phone))
            # Support both format matches
            for mock_phone in self._mock_accounts:
                mock_clean = "".join(filter(str.isdigit, mock_phone))
                if mock_clean.endswith(clean_phone) or clean_phone.endswith(mock_clean):
                    return True
            return False
        except Exception as e:
            logger.error(f"Error during phone validation: {e}")
            raise BrokerAPIError("API connection failure")

    async def generate_and_send_2fa(self, phone: str) -> str:
        """
        Generates a 2FA code, sends it through the broker systems, 
        and returns the code for bot routing.
        """
        try:
            # Simulating API latency
            # In real environment: httpx call to dispatch SMS/Email
            code = f"{random.randint(1000, 9999)}"
            self._active_2fa_codes[phone] = code
            logger.info(f"Generated 2FA code {code} for phone {phone}")
            return code
        except Exception as e:
            logger.error(f"Error generating 2FA: {e}")
            raise BrokerAPIError("Failed to send verification code")

    async def verify_code(self, phone: str, code: str) -> bool:
        """Verifies the entered 2FA code against the generated one."""
        expected_code = self._active_2fa_codes.get(phone)
        if expected_code and expected_code == code:
            # Code is consumed
            del self._active_2fa_codes[phone]
            return True
        return False

    async def get_client_id_by_phone(self, phone: str) -> Optional[str]:
        """Returns internal client ID associated with a phone number."""
        clean_phone = "".join(filter(str.isdigit, phone))
        for mock_phone, data in self._mock_accounts.items():
            mock_clean = "".join(filter(str.isdigit, mock_phone))
            if mock_clean.endswith(clean_phone) or clean_phone.endswith(mock_clean):
                return data["client_id"]
        return None

    async def get_cabinet_summary(self, client_id: str) -> Dict[str, Any]:
        """Fetches client balance and account details."""
        # Simulated API failure guardrail (10% chance for test simulation, set to 0% by default)
        # if random.random() < 0.1: raise BrokerAPIError("Broker API is offline")
        
        for phone, data in self._mock_accounts.items():
            if data["client_id"] == client_id:
                # Sum balances
                total_balance = sum(acc["balance"] for acc in data["accounts"])
                total_equity = sum(acc["equity"] for acc in data["accounts"])
                total_free_margin = sum(acc["free_margin"] for acc in data["accounts"])
                
                return {
                    "client_id": client_id,
                    "accounts": data["accounts"],
                    "total_balance": total_balance,
                    "total_equity": total_equity,
                    "total_free_margin": total_free_margin
                }
        raise BrokerAPIError("Client account data not found")

    async def get_open_positions(self, client_id: str) -> List[Dict[str, Any]]:
        """Fetches open positions and current PnL."""
        for phone, data in self._mock_accounts.items():
            if data["client_id"] == client_id:
                return data["positions"]
        return []

    async def get_transaction_history(self, client_id: str) -> List[Dict[str, Any]]:
        """Fetches trade transaction history."""
        for phone, data in self._mock_accounts.items():
            if data["client_id"] == client_id:
                return data["history"]
        return []

    async def get_quotes(self) -> List[Dict[str, Any]]:
        """Fetches latest quotes for key trading instruments."""
        # Simulate fetching live prices
        return [
            {"symbol": "EURUSD", "bid": 1.0892, "ask": 1.0894, "change": "+0.15%"},
            {"symbol": "GBPUSD", "bid": 1.2721, "ask": 1.2723, "change": "-0.08%"},
            {"symbol": "USDJPY", "bid": 156.42, "ask": 156.44, "change": "+0.32%"},
            {"symbol": "XAUUSD", "bid": 2345.50, "ask": 2346.10, "change": "+0.45%"},
            {"symbol": "BTCUSD", "bid": 68250.00, "ask": 68280.00, "change": "+1.85%"}
        ]

# Global instance of broker client
broker_api = BrokerAPIClient()
