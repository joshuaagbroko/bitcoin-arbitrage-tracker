import ccxt
from typing import Dict, Any
from src.exchanges.base_exchange import BaseExchange
from src.config.settings import Config

class BinanceClient(BaseExchange):
    """Binance exchange implementation."""
    
    def __init__(self, credentials: Dict[str, str], config: Dict[str, Any]):
        """Initialize Binance client with credentials and config."""
        self.credentials = credentials or config.binance_credentials
        binance_config = config.get_config('exchanges.binance')
        super().__init__("Binance", self.credentials, binance_config)
    
    def _create_exchange_instance(self) -> ccxt.Exchange:
        """Create Binance exchange instance with proper configuration."""
        return ccxt.binance({
            'apiKey': self.credentials['apiKey'],
            'secret': self.credentials['secret'],
            'sandbox': self.credentials.get('sandbox', False),
            'rateLimit': 1200,  # Binance rate limit
            'enableRateLimit': True,
            'options': {
                'defaultType': 'spot',  # spot, future, delivery
                'adjustForTimeDifference': True,
            },
            'timeout': 30000,  # 30 seconds timeout
        })
    
    def has_valid_credentials(self) -> bool:
        """Binance requires API key and secret."""
        return bool(
            self.credentials.get('apiKey') and 
            self.credentials.get('secret')
        )
    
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
            self.logger.error(f"Failed to fetch orderbook from Binance: {e}")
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
            self.logger.error(f"Failed to fetch 24h stats from Binance: {e}")
            return None
        
    async def get_price(self, symbol: str = "BTC/USDT") -> float:
        """Get current price for a symbol."""
        if not self.exchange:
            await self.connect()
        
        try:
            ticker = await self.exchange.fetch_ticker(symbol)
            return ticker.get('last') or ticker.get('close')
        except Exception as e:
            self.logger.error(f"Failed to fetch price from Binance: {e}")
            return None   

    async def fetch_price(self, symbol: str = "BTC/USDT") -> float:
        """Fetch current price for symbol."""
        if not self.exchange:
            if not self.connect():  # connect() is sync, returns bool
                return None
        
        try:
            ticker = await self.exchange.fetch_ticker(symbol)
            price = ticker.get('last') or ticker.get('close')
            if price and price > 0:
                return float(price)
            return None
        except Exception as e:
            self.logger.error(f"Failed to fetch price from Binance: {e}")
            return None    
    
    def connect(self) -> bool:
        """Connect to Binance exchange."""
        try:
            if not self.exchange:
                import ccxt
                self.exchange = ccxt.binance({
                    'apiKey': self.credentials.get('apiKey'),
                    'secret': self.credentials.get('secret'),
                    'sandbox': self.config.get_config('exchanges').get('binance', {}).get('sandbox', False),
                    'enableRateLimit': True,
                })
            
            # Test the connection by checking if we can access the exchange
            # Note: We don't call any API methods here to avoid rate limits
            self.logger.info("Binance client initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to connect to Binance: {e}")
            return False    