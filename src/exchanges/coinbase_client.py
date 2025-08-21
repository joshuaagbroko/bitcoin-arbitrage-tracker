import ccxt
from typing import Dict, Any, Optional
from src.exchanges.base_exchange import BaseExchange

class CoinbaseClient(BaseExchange):
    """Coinbase Pro exchange implementation."""
    
    def __init__(self, credentials: Dict[str, str], config: Dict[str, Any]):
        super().__init__("Coinbase Pro", credentials, config)
    
    def _create_exchange_instance(self) -> ccxt.Exchange:
        """Create Coinbase Pro exchange instance with proper configuration."""
        return ccxt.coinbasepro({
            'apiKey': self.credentials['apiKey'],
            'secret': self.credentials['secret'],
            'passphrase': self.credentials['passphrase'],
            'sandbox': self.credentials.get('sandbox', False),
            'rateLimit': 1000,  # Coinbase Pro rate limit
            'enableRateLimit': True,
            'timeout': 30000,  # 30 seconds timeout
        })
    
    def has_valid_credentials(self) -> bool:
        """Coinbase Pro requires API key, secret, and passphrase."""
        return bool(
            self.credentials.get('apiKey') and 
            self.credentials.get('secret') and 
            self.credentials.get('passphrase')
        )
    
    async def fetch_orderbook(self, symbol: str = "BTC/USD", limit: int = 5):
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
            self.logger.error(f"Failed to fetch orderbook from Coinbase Pro: {e}")
            return None
    
    def get_24h_stats(self, symbol: str = "BTC/USD"):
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
            self.logger.error(f"Failed to fetch 24h stats from Coinbase Pro: {e}")
            return None
    
    def normalize_symbol(self, symbol: str) -> str:
        """Convert BTC/USDT to BTC/USD for Coinbase Pro."""
        # Coinbase Pro uses USD instead of USDT
        if symbol == "BTC/USDT":
            return "BTC/USD"
        return symbol
    
    def connect(self) -> bool:
        """Connect to Coinbase exchange."""
        try:
            if not self.exchange:
                import ccxt
                self.exchange = ccxt.coinbasepro({
                    'apiKey': self.credentials.get('apiKey', ''),
                    'secret': self.credentials.get('secret', ''),
                    'password': self.credentials.get('passphrase', ''),
                    'sandbox': self.config.get_config('exchanges').get('coinbase', {}).get('sandbox', False),
                    'enableRateLimit': True,
                })
            
            self.logger.info("Coinbase client initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to connect to Coinbase: {e}")
            return False

    async def get_price(self, symbol: str = "BTC/USDT") -> Optional[float]:
        """Get current price for a symbol."""
        if not self.exchange:
            if not self.connect():
                return None
        
        try:
            # Convert symbol format for Coinbase if needed
            coinbase_symbol = symbol.replace('/', '-') if '/' in symbol else symbol
            ticker = await self.exchange.fetch_ticker(coinbase_symbol)
            return ticker.get('last') or ticker.get('close')
        except Exception as e:
            self.logger.error(f"Failed to fetch price from Coinbase: {e}")
            return None
