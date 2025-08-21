import ccxt
from typing import Dict, Any, Optional
from src.exchanges.base_exchange import BaseExchange
from src.config.settings import Config

class KuCoinClient(BaseExchange):
    """KuCoin exchange implementation."""
    
    def __init__(self, credentials: Dict[str, str], config: Config):
        """Initialize KuCoin client with credentials and config."""
        self.credentials = credentials or config.kucoin_credentials
        kucoin_config = config.get_config('exchanges.kucoin')
        super().__init__("KuCoin", self.credentials, kucoin_config)
    
    def _create_exchange_instance(self) -> ccxt.Exchange:
        """Create KuCoin exchange instance with proper configuration."""
        return ccxt.kucoin({
            'apiKey': self.credentials['apiKey'],
            'secret': self.credentials['secret'],
            'password': self.credentials['passphrase'],  # KuCoin requires passphrase
            'sandbox': self.credentials.get('sandbox', False),
            'rateLimit': 100,  # KuCoin rate limit (10 requests per second)
            'enableRateLimit': True,
            'options': {
                'defaultType': 'spot',  # spot trading
            },
            'timeout': 30000,  # 30 seconds timeout
        })
    
    def has_valid_credentials(self) -> bool:
        """KuCoin requires API key, secret, and passphrase."""
        return bool(
            self.credentials.get('apiKey') and 
            self.credentials.get('secret') and
            self.credentials.get('passphrase')
        )
    
    async def get_price(self, symbol: str = "BTC/USDT") -> Optional[float]:
        """Get current price for a symbol."""
        return await self.fetch_price(symbol)

    async def fetch_price(self, symbol: str = "BTC/USDT") -> Optional[float]:
        """Fetch current price for symbol."""
        if not self.exchange:
            if not self.connect():
                return None
        
        try:
            ticker = await self.exchange.fetch_ticker(symbol)
            price = ticker.get('last') or ticker.get('close')
            if price and price > 0:
                return float(price)
            return None
        except Exception as e:
            self.logger.error(f"Failed to fetch price from KuCoin: {e}")
            return None

    async def fetch_orderbook(self, symbol: str = "BTC/USDT", limit: int = 5):
        """Fetch order book for more accurate arbitrage calculations."""
        if not self.exchange:
            return None
        
        try:
            orderbook = await self.exchange.fetch_order_book(symbol, limit)
            return {
                'bids': orderbook.get('bids', [])[:limit],
                'asks': orderbook.get('asks', [])[:limit],
                'timestamp': orderbook.get('timestamp')
            }
        except Exception as e:
            self.logger.error(f"Failed to fetch orderbook from KuCoin: {e}")
            return None
    
    def get_24h_stats(self, symbol: str = "BTC/USDT"):
        """Get 24-hour trading statistics."""
        try:
            ticker = self.exchange.fetch_ticker(symbol)
            return {
                'volume': ticker.get('baseVolume'),
                'high': ticker.get('high'),
                'low': ticker.get('low'),
                'change': ticker.get('change'),
                'percentage': ticker.get('percentage')
            }
        except Exception as e:
            self.logger.error(f"Failed to fetch 24h stats from KuCoin: {e}")
            return None
     
    def connect(self) -> bool:
        """Connect to KuCoin exchange."""
        try:
            if not self.exchange:
                import ccxt
                self.exchange = ccxt.kucoin({
                    'apiKey': self.credentials.get('apiKey'),
                    'secret': self.credentials.get('secret'),
                    'password': self.credentials.get('passphrase'),
                    'sandbox': self.config.get_config('exchanges').get('kucoin', {}).get('sandbox', False),
                    'enableRateLimit': True,
                })
            
            self.logger.info("KuCoin client initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to connect to KuCoin: {e}")
            return False    