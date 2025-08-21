from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import ccxt
from src.utils.logger import get_logger
from src.utils.helpers import safe_get, is_valid_price

class BaseExchange(ABC):
    """Abstract base class for exchange implementations."""
    
    def __init__(self, name: str, credentials: Dict[str, str], config: Dict[str, Any]):
        self.name = name
        self.credentials = credentials
        self.config = config
        self.logger = get_logger(f"exchange.{name.lower()}")
        self.exchange = None
        self._last_price = None
        self._last_update = None
    
    @abstractmethod
    def _create_exchange_instance(self) -> ccxt.Exchange:
        """Create and configure exchange instance."""
        pass
    
    def connect(self) -> bool:
        """Initialize exchange connection."""
        try:
            self.exchange = self._create_exchange_instance()
            
            # Test connection
            if hasattr(self.exchange, 'load_markets'):
                self.exchange.load_markets()
            
            self.logger.info(f"Connected to {self.name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to connect to {self.name}: {e}")
            return False
    
    async def fetch_price(self, symbol: str = "BTC/USDT") -> Optional[float]:
        """Fetch current price for symbol."""
        if not self.exchange:
            self.logger.error(f"Exchange {self.name} not connected")
            return None
        
        try:
            ticker = await self._fetch_ticker_safe(symbol)
            if not ticker:
                return None
            
            price = safe_get(ticker, 'last') or safe_get(ticker, 'close')
            
            if is_valid_price(price):
                self._last_price = price
                self._last_update = ticker.get('timestamp')
                self.logger.debug(f"{self.name} {symbol}: {price}")
                return price
            else:
                self.logger.warning(f"Invalid price from {self.name}: {price}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error fetching price from {self.name}: {e}")
            return None
    
    async def _fetch_ticker_safe(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Safely fetch ticker with error handling."""
        try:
            if hasattr(self.exchange, 'fetch_ticker'):
                return await self.exchange.fetch_ticker(symbol)
            else:
                # Fallback for synchronous exchanges
                return self.exchange.fetch_ticker(symbol)
        except Exception as e:
            self.logger.error(f"Ticker fetch failed for {self.name}: {e}")
            return None
    
    def get_trading_fee(self) -> float:
        """Get trading fee rate for this exchange."""
        return self.config.get('trading_fee', 0.001)
    
    def get_withdrawal_fee(self) -> float:
        """Get withdrawal fee for this exchange."""
        return self.config.get('withdrawal_fee', 0.001)
    
    def is_enabled(self) -> bool:
        """Check if exchange is enabled in config."""
        return self.config.get('enabled', True)
    
    def has_valid_credentials(self) -> bool:
        """Check if exchange has required credentials."""
        return bool(self.credentials.get('apiKey') and self.credentials.get('secret'))
    
    async def close(self):
        """Close exchange connection."""
        if self.exchange and hasattr(self.exchange, 'close'):
            await self.exchange.close()
        return True
    
    async def get_price(self, symbol: str = "BTC/USDT") -> Optional[float]:
        """Get current price for symbol - alias for fetch_price for compatibility."""
        return await self.fetch_price(symbol)

    @property
    def last_price(self) -> Optional[float]:
        """Get last fetched price."""
        return self._last_price
    
    @property
    def last_update(self) -> Optional[int]:
        """Get timestamp of last price update."""
        return self._last_update
    
    def __str__(self) -> str:
        return f"{self.name} Exchange"
    
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}({self.name})>"