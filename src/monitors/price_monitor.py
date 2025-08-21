import asyncio
import time
from typing import Dict, List, Optional, Any
from datetime import datetime
from src.exchanges.base_exchange import BaseExchange
from src.exchanges.binance_client import BinanceClient
from src.exchanges.coinbase_client import CoinbaseClient
from src.monitors.arbitrage_calculator import ArbitrageCalculator
from src.utils.logger import get_logger
from src.utils.helpers import retry_on_failure

class PriceMonitor:
    """Real-time price monitoring across multiple exchanges."""
    
    def __init__(self, config, exchanges=None):
        self.config = config
        self.logger = get_logger("price.monitor")
        
        # Use passed exchanges or create new ones
        if exchanges:
            self.exchanges = list(exchanges.values())
            self.logger.info(f"Using {len(self.exchanges)} exchanges from main app")
        else:
            self.exchanges: List[BaseExchange] = []
            # Initialize exchanges
            self._setup_exchanges()
        
        self.arbitrage_calc = ArbitrageCalculator(config)
        self.symbol = config.get('monitoring.trading_symbol', 'BTC/USDT')
        self.check_interval = config.get('monitoring.price_check_interval', 60)
        self.is_running = False
        
        # Price storage
        self.current_prices: Dict[str, float] = {}
        self.last_update: Dict[str, datetime] = {}
        
        if len(self.exchanges) < 2:
            self.logger.error("Need at least 2 exchanges for arbitrage monitoring")
    '''
    def _setup_exchanges(self):
        """Initialize exchange clients based on configuration."""
        
        # Setup Binance
        if self.config.get('exchanges.binance.enabled', True):
            binance_creds = self.config.binance_credentials
            # FIXED: Pass self.config instead of binance_config dict
            binance = BinanceClient(credentials=binance_creds, config=self.config)
            if binance.has_valid_credentials():
                self.exchanges.append(binance)
                self.logger.info("Binance client initialized")
            else:
                self.logger.warning("Binance credentials not found or invalid")
        
        # Setup Coinbase Pro
        if self.config.get('exchanges.coinbase.enabled', True):
            coinbase_creds = self.config.coinbase_credentials
            # FIXED: Pass self.config instead of coinbase_config dict
            coinbase = CoinbaseClient(credentials=coinbase_creds, config=self.config)
            if coinbase.has_valid_credentials():
                self.exchanges.append(coinbase)
                self.logger.info("Coinbase Pro client initialized")
            else:
                self.logger.warning("Coinbase Pro credentials not found or invalid")
        
        if len(self.exchanges) < 2:
            self.logger.error("Need at least 2 exchanges for arbitrage monitoring")
    '''
            
    async def connect_exchanges(self) -> bool:
        """Connect to all configured exchanges."""
        connected = []
        
        for exchange in self.exchanges:
            if await self._connect_exchange_safe(exchange):
                connected.append(exchange)
                self.logger.info(f"Successfully connected to {exchange.name}")
            else:
                self.logger.error(f"Failed to connect to {exchange.name}")
        
        self.exchanges = connected
        return len(self.exchanges) >= 2
    
    async def _connect_exchange_safe(self, exchange: BaseExchange) -> bool:
        """Safely connect to exchange with retry logic."""
        try:
            return await retry_on_failure(
                lambda: exchange.connect(),
                max_retries=3,
                delay=2.0
            )
        except Exception as e:
            self.logger.error(f"Failed to connect to {exchange.name}: {e}")
            return False
    
    async def fetch_all_prices(self, symbol: str = "BTC/USDT") -> Dict[str, Optional[float]]:
        """Fetch prices from all connected exchanges simultaneously."""
        
        tasks = []
        exchange_names = []
        
        for exchange in self.exchanges:
            # Normalize symbol for each exchange
            symbol = exchange.normalize_symbol(self.symbol) if hasattr(exchange, 'normalize_symbol') else self.symbol
            tasks.append(exchange.fetch_price(symbol))
            exchange_names.append(exchange.name)
        
        try:
            # Execute all price fetches concurrently
            prices = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Process results
            price_data = {}
            for i, (name, price) in enumerate(zip(exchange_names, prices)):
                if isinstance(price, Exception):
                    self.logger.error(f"Error fetching price from {name}: {price}")
                    price_data[name] = None
                else:
                    price_data[name] = price
                    self.current_prices[name] = price
                    self.last_update[name] = datetime.now()
            
            return price_data
            
        except Exception as e:
            self.logger.error(f"Error in concurrent price fetching: {e}")
            return {}
    
    async def check_arbitrage_opportunities(self) -> List[Any]:
        """Check for arbitrage opportunities between all exchange pairs."""
        
        price_data = await self.fetch_all_prices()
        opportunities = []
        
        # Check all exchange pairs
        exchange_names = list(price_data.keys())
        
        for i in range(len(exchange_names)):
            for j in range(i + 1, len(exchange_names)):
                name1, name2 = exchange_names[i], exchange_names[j]
                price1, price2 = price_data[name1], price_data[name2]
                
                if price1 is not None and price2 is not None:
                    # Get exchange fee rates
                    exchange1 = next(e for e in self.exchanges if e.name == name1)
                    exchange2 = next(e for e in self.exchanges if e.name == name2)
                    
                    opportunity = self.arbitrage_calc.analyze_prices(
                        name1, price1, name2, price2,
                        exchange1.get_trading_fee(),
                        exchange2.get_trading_fee()
                    )
                    
                    if opportunity:
                        opportunities.append(opportunity)
        
        return opportunities
    
    async def start_monitoring(self, callback=None):
        """Start continuous price monitoring."""
        
        if not await self.connect_exchanges():
            self.logger.error("Failed to connect to sufficient exchanges")
            return False
        
        self.is_running = True
        self.logger.info(f"Starting price monitoring for {self.symbol}")
        
        try:
            while self.is_running:
                start_time = time.time()
                
                # Check for opportunities
                opportunities = await self.check_arbitrage_opportunities()
                
                # Execute callback if provided
                if callback and opportunities:
                    for opportunity in opportunities:
                        callback(opportunity)
                
                # Calculate sleep time to maintain interval
                elapsed = time.time() - start_time
                sleep_time = max(0, self.check_interval - elapsed)
                
                if sleep_time > 0:
                    await asyncio.sleep(sleep_time)
                
        except KeyboardInterrupt:
            self.logger.info("Monitoring stopped by user")
        except Exception as e:
            self.logger.error(f"Error in monitoring loop: {e}")
        finally:
            self.is_running = False
    
    def stop_monitoring(self):
        """Stop price monitoring."""
        self.is_running = False
        self.logger.info("Stopping price monitoring...")
    
    def get_status(self) -> Dict[str, Any]:
        """Get current monitoring status."""
        return {
            'is_running': self.is_running,
            'connected_exchanges': len(self.exchanges),
            'current_prices': self.current_prices.copy(),
            'last_updates': {k: v.isoformat() for k, v in self.last_update.items()},
            'monitoring_symbol': self.symbol,
            'check_interval': self.check_interval
        }