import asyncio
import signal
import sys
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from pathlib import Path

# Add src to path for imports
sys.path.append(str(Path(__file__).parent))

from src.config.settings import config 
from src.exchanges.binance_client import BinanceClient
from src.exchanges.kucoin_client import KuCoinClient
from src.exchanges.coinbase_client import CoinbaseClient
from src.monitors.price_monitor import PriceMonitor
from src.monitors.arbitrage_calculator import ArbitrageCalculator
from src.alerts.console_alert import ConsoleAlert
from src.alerts.email_alert import EmailAlert
from src.data.data_manager import DataManager
from src.data.price_history import PriceHistoryAnalyzer
from src.utils.logger import get_logger
from src.utils.helpers import retry_on_failure
from src.exchanges.demo_client import DemoExchange
from datetime import datetime


class ArbitrageMonitorApp:
    """Main application orchestrator for crypto arbitrage monitoring."""
    
    def __init__(self, config_path: Optional[str] = None):
        # Load configuration
        if config_path:
                # If custom config path provided, create new Config instance
                from src.config.settings import Config
                self.config = Config(config_path)
        else:
                self.config = config
        # Initialize logger
        self.logger = get_logger("main")
        
        # Initialize components
        self.exchanges = {}
        self.price_monitor = None
        self.arbitrage_calc = None
        self.console_alert = None
        self.email_alert = None
        self.data_manager = None
        self.history_analyzer = None
        
        # Runtime state
        self.running = False
        self.last_cleanup = datetime.now()
        self.error_count = 0
        self.max_errors = self.config.get_config('max_consecutive_errors', 10)
        
        # Statistics
        self.stats = {
            'start_time': None,
            'opportunities_found': 0,
            'profitable_opportunities': 0,
            'price_checks': 0,
            'errors': 0
        }
        
        
    async def initialize(self) -> bool:
        """Initialize all components and connections."""
        try:
            self.logger.info("Initializing Arbitrage Monitor...")
            
            # Initialize data manager
            self.data_manager = DataManager(self.config)
            
            self.history_analyzer = PriceHistoryAnalyzer(self.data_manager)
            
            # Initialize exchanges
            self._initialize_exchanges()
            
            # Initialize monitoring components
            try:
                # Pass the exchanges we already created
                self.price_monitor = PriceMonitor(self.config, self.exchanges)
            except Exception as e:
                raise
            
            try:
                self.arbitrage_calc = ArbitrageCalculator(self.config)
            except Exception as e:
                raise
            
            # Initialize alerts
            try:
                self.console_alert = ConsoleAlert(self.config)
            except Exception as e:
                raise
            
            try:
                self.email_alert = EmailAlert(self.config)
            except Exception as e:
                raise
            
            # Test connections
            if not await self._test_connections():
                self.logger.error("Failed to establish exchange connections")
                return False
            
            
            self.logger.info("Initialization complete")
            return True
            
        except Exception as e:
            self.logger.error(f"Initialization failed: {e}")
            return False
        
        
    def _initialize_exchanges(self):
        """Initialize exchange clients based on configuration."""
        print("🏗️  Initializing exchange connections...")
        self.exchanges = {}
        
        exchange_configs = self.config.get_config('exchanges')
        
        for exchange_name, exchange_config in exchange_configs.items():
            if not exchange_config.get('enabled', False):
                continue
                
            try:
                if self.config.is_demo_mode:
                    print(f"   Demo Mode: Creating simulated {exchange_name} client")
                    client = DemoExchange(
                        name=exchange_name.title(),
                        credentials={},
                        config=self.config
                    )
                else:
                    credentials = self.config.get_credentials(exchange_name)
                    
                    if exchange_name == 'binance':
                        client = BinanceClient(credentials=credentials, config=self.config)
                    elif exchange_name == 'kucoin':
                        client = KuCoinClient(credentials=credentials, config=self.config)
                    elif exchange_name == 'coinbase':
                        client = CoinbaseClient(credentials=credentials, config=self.config)
                    else:
                        print(f"   ⚠️  Unknown exchange: {exchange_name}")
                        continue
                
                # Connect asynchronously
                if hasattr(client, 'connect'):
                    success = client.connect()
                    if success:
                       self.exchanges[exchange_name] = client
                       print(f"   ✅ Initialized {exchange_name.title()} client")
                    else:
                          print(f"   ❌ Failed to connect {exchange_name.title()}")
                else:
                    self.exchanges
                    print(f" {exchange_name.title()} client initialized")           
            except Exception as e:
                print(f"   ❌ Failed to initialize {exchange_name}: {e}")
                continue
        
        print(f"📊 Initialized {len(self.exchanges)} exchange clients")
        return bool(self.exchanges)  
    
    async def _test_connections(self) -> bool:
        """Test connections to all exchanges."""
        print("🔍 Testing exchange connections...")
        
        if not self.exchanges:
            print("   ❌ No exchanges to test")
            return False
        
        results = {}
        
        for name, exchange in self.exchanges.items():
            try:
                print(f"   Testing {name.title()}...")
                
                price_result = exchange.get_price()
                
                if asyncio.iscoroutine(price_result):
                    price = await price_result
                else:
                    price = price_result
                
                if price is not None:
                   print(f" {name.title()}: ${price:,.2f}")     
                   results[name] = True
                else:
                    print(f"   ❌ {name.title()} returned Null price")
                    results[name] = False
            except Exception as e:
                print(f"   ❌ {name.title()} failed: {str(e)}")
                import traceback
                traceback.print_exc()
                results[name] = False
                            
        success_count = sum(results.values())
        print(f"\n✅ {success_count}/{len(results)} exchanges working")
        
        return success_count > 0
    
    def _display_startup_banner(self):
        """Display professional startup banner."""
        print("\n" + "="*60)
        print("🚀 BITCOIN ARBITRAGE MONITORING SYSTEM")
        print("="*60)
        
        if self.config.is_demo_mode:
            print("🎭 PORTFOLIO DEMONSTRATION MODE")
            print("   • Real-time simulated market data")
            print("   • Live arbitrage detection algorithms") 
            print("   • Professional monitoring dashboard")
            print("   • Production-ready architecture")
            print("   • Secure credential management")
            print("-" * 60)
            print("📝 Note: Demo uses simulated prices for safe evaluation")
            print("🔑 Production mode requires valid exchange API credentials")
            print("-" * 60)
        else:
            print("🔴 LIVE TRADING MODE")
            print("   • Real exchange connections")
            print("   • Actual market prices")
            print("   • Live arbitrage opportunities")
            print("-" * 60)
        
        print(f"📅 Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        enabled_exchanges = []
        exchange_configs = self.config.get_config('exchanges')
        for name, config in exchange_configs.items():
            if config.get('enabled', False):
                enabled_exchanges.append(name.title())
        
        print(f"🔄 Monitoring: {', '.join(enabled_exchanges)}")
        print(f"💰 Trading Pair: {self.config.get_config('monitoring.trading_symbol')}")
        print(f"⚡ Arbitrage Threshold: {self.config.get_config('monitoring.arbitrage_threshold')}%")
        print(f"🕒 Check Interval: {self.config.get_config('monitoring.price_check_interval')}s")
        print("="*60 + "\n")
        
    async def run(self):
        """Main monitoring loop."""
        self.running = True
        self.stats['start_time'] = datetime.now()
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        self.logger.info("Starting arbitrage monitoring...")
        self.console_alert.show_startup_message(self.config)
        
        monitoring_config = self.config.get_config('monitoring', {})
        check_interval = monitoring_config.get('check_interval', 30)
        symbol = monitoring_config.get('symbol', 'BTC/USDT')
        
        try:
            while self.running:
                cycle_start = datetime.now()
                
                # Monitor prices and check for opportunities
                await self._monitoring_cycle(symbol)
                
                # Periodic maintenance
                await self._periodic_maintenance()
                
                # Calculate sleep time to maintain interval
                cycle_time = (datetime.now() - cycle_start).total_seconds()
                sleep_time = max(0, check_interval - cycle_time)
                
                if sleep_time > 0:
                    await asyncio.sleep(sleep_time)
                
        except KeyboardInterrupt:
            self.logger.info("Received shutdown signal")
        except Exception as e:
            self.logger.error(f"Fatal error in monitoring loop: {e}")
        finally:
            await self._shutdown()
    
    async def _monitoring_cycle(self, symbol: str):
        """Single monitoring cycle - check prices and analyze opportunities."""
        try:
            self.stats['price_checks'] += 1
            
            # Get current prices from all exchanges
            prices = await self.price_monitor.fetch_all_prices(symbol)
            
            if not prices or len(prices) < 2:
                self.logger.warning("Insufficient price data for analysis")
                self.error_count += 1
                return
            
            # Save price data
            timestamp = datetime.now()
            for exchange, price in prices.items():
                if price is not None:
                    self.data_manager.save_price_data(exchange, symbol, price, timestamp)
            
            # Calculate arbitrage opportunities
            opportunities = self.arbitrage_calc.find_opportunities(prices, symbol)
            
            # Process each opportunity
            for opportunity in opportunities:
                self.stats['opportunities_found'] += 1
                
                if opportunity.is_profitable:
                    self.stats['profitable_opportunities'] += 1
                
                # Save opportunity
                self.data_manager.save_opportunity(opportunity, timestamp)
                
                # Send alerts
                self.console_alert.show_opportunity(opportunity)
                
                if opportunity.is_profitable:
                    await self._send_email_alert(opportunity)
            
            # Reset error count on successful cycle
            self.error_count = 0
            
        except Exception as e:
            self.logger.error(f"Error in monitoring cycle: {e}")
            self.stats['errors'] += 1
            self.error_count += 1
            
            if self.error_count >= self.max_errors:
                self.logger.error(f"Too many consecutive errors ({self.error_count}), stopping")
                self.running = False
    
    @retry_on_failure(max_retries=3, delay=1.0)
    async def _send_email_alert(self, opportunity):
        """Send email alert with retry logic."""
        if self.email_alert.enabled:
            success = self.email_alert.send_opportunity_alert(opportunity)
            if not success:
                raise Exception("Email alert failed")
    
    async def _periodic_maintenance(self):
        """Perform periodic maintenance tasks."""
        now = datetime.now()
        
        # Run cleanup every 6 hours
        if (now - self.last_cleanup).total_seconds() > 21600:  # 6 hours
            self.logger.info("Running periodic maintenance...")
            
            # Cleanup old data
            self.data_manager.cleanup_old_data()
            
            # Update runtime stats
            runtime_stats = self._get_runtime_stats()
            self.data_manager.save_runtime_config(runtime_stats)
            
            # Show periodic summary
            self.console_alert.show_periodic_summary(runtime_stats)
            
            self.last_cleanup = now
    
    def _get_runtime_stats(self) -> Dict[str, Any]:
        """Get current runtime statistics."""
        uptime = datetime.now() - self.stats['start_time'] if self.stats['start_time'] else timedelta(0)
        
        return {
            'last_update': datetime.now().isoformat(),
            'uptime_hours': uptime.total_seconds() / 3600,
            'is_running': self.running,
            'connected_exchanges': list(self.exchanges.keys()),
            'monitoring_symbol': self.config.get_config('monitoring', {}).get('symbol', 'BTC/USDT'),
            'check_interval': self.config.get_config('monitoring', {}).get('check_interval', 30),
            'opportunities_found': self.stats['opportunities_found'],
            'profitable_opportunities': self.stats['profitable_opportunities'],
            'price_checks': self.stats['price_checks'],
            'errors': self.stats['errors'],
            'profitability_rate': (self.stats['profitable_opportunities'] / max(1, self.stats['opportunities_found'])) * 100
        }
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        self.logger.info(f"Received signal {signum}, initiating shutdown...")
        self.running = False
    
    async def _shutdown(self):
        """Graceful shutdown procedure."""
        self.logger.info("Shutting down Arbitrage Monitor...")
        
        try:
            # Save final stats
            final_stats = self._get_runtime_stats()
            self.data_manager.save_runtime_config(final_stats)
            
            # Show final summary
            self.console_alert.show_shutdown_summary(final_stats)
            
            # Close exchange connections
            for name, exchange in self.exchanges.items():
                try:
                    await exchange.close()
                    self.logger.info(f"Closed {name} connection")
                except Exception as e:
                    self.logger.error(f"Error closing {name}: {e}")
            
        except Exception as e:
            self.logger.error(f"Error during shutdown: {e}")
        
        self.logger.info("Shutdown complete")
    
    def get_status(self) -> Dict[str, Any]:
        """Get current application status."""
        return {
            'running': self.running,
            'stats': self.stats.copy(),
            'config_loaded': bool(self.config),
            'exchanges_connected': len(self.exchanges),
            'last_cleanup': self.last_cleanup.isoformat()
        }
    
# CLI interface for running the application
async def main():
    """Main entry point for CLI execution."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Crypto Arbitrage Monitor')
    parser.add_argument('--config', help='Path to configuration file')
    parser.add_argument('--test-only', action='store_true', help='Test connections and exit')
    args = parser.parse_args()
    
    app = ArbitrageMonitorApp(config_path=args.config)
    
    if not await app.initialize():
        print("Failed to initialize application")
        sys.exit(1)
    
    if args.test_only:
        print("Connection test successful")
        sys.exit(0)
    
    await app.run()

if __name__ == "__main__":
    asyncio.run(main())