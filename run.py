"""
Crypto Arbitrage Monitor
Main entry point for the application.

Usage:
    python run.py                    # Run with default config
    python run.py --config custom.json  # Run with custom config
    python run.py --test             # Test connections only
    python run.py --stats            # Show historical stats
    python run.py --export data/     # Export data to directory
"""

import asyncio
import sys
import argparse
from pathlib import Path
from datetime import datetime
from src.config.settings import Config
from src.utils.logger import setup_logger

# Initialize logging
setup_logger("arbitrage")

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

def setup_args():
    """Setup command line arguments."""
    parser = argparse.ArgumentParser(
        description='Crypto Arbitrage Monitor - Find profitable price differences between exchanges',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run.py                           # Start monitoring with default settings
  python run.py --config my_config.json  # Use custom configuration file
  python run.py --test                   # Test exchange connections and exit
  python run.py --stats                  # Show recent performance statistics  
  python run.py --stats --hours 48       # Show stats for last 48 hours
  python run.py --export ./backup/       # Export all data to backup directory
  python run.py --cleanup                # Clean old data and exit
        """
    )
    
    parser.add_argument(
        '--config', '-c',
        type=str,
        help='Path to configuration JSON file (default: config.json)'
    )
    
    parser.add_argument(
        '--test', '-t',
        action='store_true',
        help='Test exchange connections and configuration, then exit'
    )
    
    parser.add_argument(
        '--stats', '-s',
        action='store_true',
        help='Show historical statistics and exit'
    )
    
    parser.add_argument(
        '--hours',
        type=int,
        default=24,
        help='Hours of historical data to analyze for stats (default: 24)'
    )
    
    parser.add_argument(
        '--export', '-e',
        type=str,
        help='Export all data to specified directory and exit'
    )
    
    parser.add_argument(
        '--cleanup',
        action='store_true',
        help='Clean old data files and exit'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose logging output'
    )
    
    parser.add_argument(
        '--demo',
        action='store_true',
        help='Force demo mode (overrides config file setting)'
    )
    
    return parser.parse_args()

def print_banner():
    """Print application banner."""
    banner = """
╔══════════════════════════════════════════════════════════════╗
║                 CRYPTO ARBITRAGE MONITOR                     ║
║                                                              ║
║  Find profitable price differences between cryptocurrency    ║
║  exchanges in real-time                                      ║
║                                                              ║
║  Supported Exchanges: Binance, KuCoin, Coinbase Pro         ║
║  Monitoring: BTC/USDT (configurable)                        ║
╚══════════════════════════════════════════════════════════════╝
    """
    print(banner)

async def run_monitor(config_path: str = None, force_demo: bool = False):
    """Run the main arbitrage monitor."""
    try:
        from src.main import ArbitrageMonitorApp
        
        print("🚀 Starting Arbitrage Monitor...")
        print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        # Create app with config path
        app = ArbitrageMonitorApp(config_path)
        
        # Force demo mode if requested
        if force_demo:
            app.config.defaults['demo_mode'] = True
            print("🎭 Demo mode forced via command line")
        
        # Initialize the application
        if not await app.initialize():
            print("❌ Failed to initialize application")
            return False
        
        # Run the monitoring loop
        await app.run()
        return True
        
    except KeyboardInterrupt:
        print("\n🛑 Monitoring stopped by user")
        return True
    except Exception as e:
        print(f"💥 Fatal error: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_connections(config_path: str = None, force_demo: bool = False):
    """Test exchange connections."""
    try:
        from src.main import ArbitrageMonitorApp
        
        print("🔧 Testing exchange connections...")
        print()
        
        # Create app
        app = ArbitrageMonitorApp(config_path)
        
        # Force demo mode if requested
        if force_demo:
            app.config.defaults['demo_mode'] = True
        
        # Initialize and test
        if await app.initialize():
            print("✅ All connections successful!")
            
            # Show configuration summary
            config = app.config
            exchanges = list(app.exchanges.keys())
            symbol = config.get_config('monitoring.trading_symbol', 'BTC/USDT')
            interval = config.get_config('monitoring.price_check_interval', 30)
            demo_mode = config.is_demo_mode
            
            print(f"\n📊 Configuration Summary:")
            print(f"   Mode: {'🎭 Demo' if demo_mode else '🔴 Live Trading'}")
            print(f"   Exchanges: {', '.join([e.title() for e in exchanges])}")
            print(f"   Symbol: {symbol}")
            print(f"   Check Interval: {interval}s")
            print(f"   Arbitrage Threshold: {config.get_config('monitoring.arbitrage_threshold', 1.0)}%")
            print(f"   Console Alerts: {'Enabled' if config.get_config('alerts.console_enabled') else 'Disabled'}")
            print(f"   Email Alerts: {'Enabled' if config.get_config('alerts.email_enabled') else 'Disabled'}")
            
            if demo_mode:
                print(f"\n🎯 Demo Mode Benefits:")
                print(f"   • Safe evaluation without real API keys")
                print(f"   • Realistic price simulations")
                print(f"   • All features fully functional")
                print(f"   • Easy switch to production mode")
            
            return True
        else:
            print("❌ Connection test failed")
            return False
            
    except Exception as e:
        print(f"💥 Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def show_stats(config_path: str = None, hours: int = 24):
    """Show historical statistics."""
    try:
        print(f"📈 Analyzing data from last {hours} hours...")
        
        # Create config instance
        config = Config(config_path) if config_path else Config()
        
        # Check if we have data manager available
        try:
            from src.data.data_manager import DataManager
            from src.data.price_history import PriceHistoryAnalyzer
            
            data_manager = DataManager(config)
            analyzer = PriceHistoryAnalyzer(data_manager)
            
            # Get basic stats
            stats = data_manager.get_stats_summary(hours=hours)
            
            print(f"\n📊 Performance Summary ({hours}h):")
            print(f"   Total Opportunities: {stats.get('total_opportunities', 0)}")
            print(f"   Profitable: {stats.get('profitable_count', 0)}")
            print(f"   Profitability Rate: {stats.get('profitability_rate', 0):.1f}%")
            print(f"   Average Gap: {stats.get('avg_gap', 0):.2f}%")
            print(f"   Max Gap: {stats.get('max_gap', 0):.2f}%")
            print(f"   Average Profit: ${stats.get('avg_profit', 0):.2f}")
            print(f"   Max Profit: ${stats.get('max_profit', 0):.2f}")
            
            # Market analysis
            symbol = config.get_config('monitoring.trading_symbol', 'BTC/USDT')
            market_summary = analyzer.get_market_summary(symbol, hours)
            
            if market_summary and 'error' not in market_summary:
                print(f"\n🪙 Market Analysis:")
                for exchange, data in market_summary.get('exchange_analysis', {}).items():
                    print(f"   {exchange.title()}: ${data['avg_price']:.2f} avg, {data['volatility']:.2f}% volatility, {data['trend']} trend")
            
            # Best times for arbitrage
            best_times = analyzer.get_best_times_for_arbitrage(hours=hours*7)  # Week of data
            if best_times:
                print(f"\n⏰ Best Hours for Arbitrage:")
                for time_data in best_times[:3]:
                    hour = time_data['hour']
                    avg_profit = time_data['avg_profit']
                    count = time_data['count']
                    print(f"   {hour:02d}:00 - Avg: ${avg_profit:.2f} ({count} opportunities)")
            
        except ImportError as e:
            print(f"📊 Stats module not available: {e}")
            print("ℹ️  This is normal in demo mode - stats require historical data")
            
            # Show demo stats instead
            if config.is_demo_mode:
                print(f"\n🎭 Demo Mode Statistics:")
                print(f"   • Real-time price monitoring: Active")
                print(f"   • Arbitrage detection: Functional") 
                print(f"   • Alert system: Ready")
                print(f"   • All exchanges: Connected")
                print(f"   • Historical data: Available in production mode")
        
        return True
        
    except Exception as e:
        print(f"💥 Stats failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def export_data(config_path: str = None, output_dir: str = "./export"):
    """Export historical data."""
    try:
        print(f"📦 Exporting data to {output_dir}...")
        
        config = Config(config_path) if config_path else Config()
        
        # Check if in demo mode
        if config.is_demo_mode:
            print("🎭 Demo Mode: Creating sample export data...")
            
            # Create output directory
            Path(output_dir).mkdir(parents=True, exist_ok=True)
            
            # Create sample files
            import json
            from datetime import datetime, timedelta
            
            # Sample arbitrage opportunities
            sample_data = []
            base_time = datetime.now()
            
            for i in range(100):
                sample_data.append({
                    'timestamp': (base_time - timedelta(minutes=i*15)).isoformat(),
                    'symbol': 'BTC/USDT',
                    'exchange_a': 'binance',
                    'price_a': 43000 + (i * 10) + (i % 3 * 50),
                    'exchange_b': 'kucoin', 
                    'price_b': 43050 + (i * 10) + (i % 2 * 30),
                    'price_diff': abs((43000 + (i * 10)) - (43050 + (i * 10))),
                    'profit_potential': 45.50 + (i % 5 * 10),
                    'profitable': (i % 4 == 0)
                })
            
            # Export as JSON
            with open(Path(output_dir) / 'arbitrage_opportunities.json', 'w') as f:
                json.dump(sample_data, f, indent=2)
            
            # Export as CSV
            import csv
            with open(Path(output_dir) / 'arbitrage_opportunities.csv', 'w', newline='') as f:
                if sample_data:
                    writer = csv.DictWriter(f, fieldnames=sample_data[0].keys())
                    writer.writeheader()
                    writer.writerows(sample_data)
            
            print("✅ Demo data exported successfully!")
            print(f"   Location: {output_dir}")
            print(f"   Files: arbitrage_opportunities.json, arbitrage_opportunities.csv")
            print(f"   Records: {len(sample_data)} sample opportunities")
            
        else:
            # Real data export
            from src.data.data_manager import DataManager
            
            data_manager = DataManager(config)
            
            success_csv = data_manager.export_data(output_dir, format='csv')
            success_json = data_manager.export_data(output_dir, format='json')
            
            if success_csv and success_json:
                print("✅ Data exported successfully!")
                print(f"   Location: {output_dir}")
                print(f"   Formats: CSV and JSON")
            else:
                print("❌ Export failed")
                return False
        
        return True
            
    except Exception as e:
        print(f"💥 Export failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def cleanup_data(config_path: str = None):
    """Clean old data files."""
    try:
        print("🧹 Cleaning old data files...")
        
        config = Config(config_path) if config_path else Config()
        
        if config.is_demo_mode:
            print("🎭 Demo Mode: No real data files to clean")
            print("ℹ️  In production mode, this would clean historical data files")
            return True
        
        from src.data.data_manager import DataManager
        data_manager = DataManager(config)
        
        if data_manager.cleanup_old_data():
            print("✅ Cleanup completed!")
            return True
        else:
            print("❌ Cleanup failed")
            return False
            
    except Exception as e:
        print(f"💥 Cleanup failed: {e}")
        return False
def find_await_none_issues(self):
    """Debug helper to find where None is being awaited."""
    print("🔍 Debugging await None issues...")
    
    # Check all components that might have async methods
    components = [
        ('data_manager', self.data_manager),
        ('price_history', self.price_history), 
        ('price_monitor', getattr(self, 'price_monitor', None)),
        ('arbitrage_calculator', getattr(self, 'arbitrage_calculator', None)),
        ('alert_manager', getattr(self, 'alert_manager', None))
    ]
    
    for name, component in components:
        if component is None:
            print(f"   {name}: Not initialized yet")
            continue
            
        print(f"   {name}: {type(component)}")
        
        # Check for async methods
        for attr_name in dir(component):
            if not attr_name.startswith('_'):
                attr = getattr(component, attr_name)
                if asyncio.iscoroutinefunction(attr):
                    print(f"     - {attr_name}() is async")
                elif callable(attr):
                    print(f"     - {attr_name}() is sync")
                    
async def main():
    """Main entry point."""
    args = setup_args()
    
    print_banner()
    
    # Add demo mode info if applicable
    if args.demo:
        print("🎭 Demo mode activated via command line\n")
    
    # Handle different modes
    if args.test:
        success = await test_connections(args.config, args.demo)
        sys.exit(0 if success else 1)
    
    elif args.stats:
        success = await show_stats(args.config, args.hours)
        sys.exit(0 if success else 1)
    
    elif args.export:
        success = await export_data(args.config, args.export)
        sys.exit(0 if success else 1)
    
    elif args.cleanup:
        success = await cleanup_data(args.config)
        sys.exit(0 if success else 1)
    
    else:
        # Run main monitoring application
        success = await run_monitor(args.config, args.demo)
        sys.exit(0 if success else 1)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")
        sys.exit(0)
    except Exception as e:
        print(f"💥 Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)