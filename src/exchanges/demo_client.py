import asyncio
import time
import random
from typing import Optional
import ccxt
from src.exchanges.base_exchange import BaseExchange

class DemoExchange(BaseExchange):
    """Demo exchange client that simulates real exchange behavior."""
    
    def __init__(self, name: str, credentials: dict, config):
        super().__init__(name, credentials, config)
        self._prices = {
            'BTC/USDT': random.uniform(30000, 40000),
            'ETH/USDT': random.uniform(1500, 2500)
        }
        self.connected = True 
        
    def _create_exchange_instance(self) :
        """Create a mock exchange instance for demo purposes."""
        return None
    
    def connect(self) -> bool:
        """Simulate exchange connection."""
        return True
    async def close(self):
        """Close demo exchange connection (no-op for demo)."""
        self.connected = False
        return True
    
    async def fetch_price(self, symbol: str = "BTC/USDT") -> Optional[float]:
        """Simulate price fetching with random variations."""
        await asyncio.sleep(random.uniform(0.1, 0.5))  # Simulate network delay
        
        # Update price with small random walk
        current = self._prices.get(symbol)
        if current is None:
            current = random.uniform(100, 500)
        
        change = random.uniform(-0.02, 0.02)
        new_price = current * (1 + change)
        self._prices[symbol] = new_price
        
        return round(new_price, 2)
    
    async def get_price(self, symbol: str = "BTC/USDT") -> Optional[float]:
        """Alias for fetch_price."""
        return await self.fetch_price(symbol)