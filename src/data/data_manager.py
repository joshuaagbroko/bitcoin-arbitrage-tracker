import pandas as pd
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from pathlib import Path
from src.monitors.arbitrage_calculator import ArbitrageOpportunity
from src.utils.logger import get_logger

class DataManager:
    """Manages data persistence for price history and arbitrage opportunities."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = get_logger("data.manager")
        
        # Data directories
        self.data_dir = Path(config.get('data_directory', 'data'))
        self.prices_file = self.data_dir / 'price_history.csv'
        self.opportunities_file = self.data_dir / 'opportunities.csv'
        self.config_file = self.data_dir / 'runtime_config.json'
        
        # Create directories
        self.data_dir.mkdir(exist_ok=True)
        
        # Data retention settings
        self.max_days_history = config.get('data_retention_days', 30)
        
    def save_price_data(self, exchange: str, symbol: str, price: float, timestamp: Optional[datetime] = None) -> bool:
        """Save price data to CSV."""
        try:
            if timestamp is None:
                timestamp = datetime.now()
            
            # Create data row
            data = {
                'timestamp': timestamp.isoformat(),
                'exchange': exchange,
                'symbol': symbol,
                'price': price
            }
            
            # Append to CSV
            df = pd.DataFrame([data])
            
            if self.prices_file.exists():
                df.to_csv(self.prices_file, mode='a', header=False, index=False)
            else:
                df.to_csv(self.prices_file, index=False)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to save price data: {e}")
            return False
    
    def save_opportunity(self, opportunity: ArbitrageOpportunity, timestamp: Optional[datetime] = None) -> bool:
        """Save arbitrage opportunity to CSV."""
        try:
            if timestamp is None:
                timestamp = datetime.now()
            
            data = {
                'timestamp': timestamp.isoformat(),
                'symbol': opportunity.symbol,
                'buy_exchange': opportunity.buy_exchange,
                'sell_exchange': opportunity.sell_exchange,
                'buy_price': opportunity.buy_price,
                'sell_price': opportunity.sell_price,
                'percentage_diff': opportunity.percentage_diff,
                'absolute_diff': opportunity.absolute_diff,
                'gross_profit': opportunity.gross_profit,
                'net_profit': opportunity.net_profit,
                'is_profitable': opportunity.is_profitable,
                'roi_1000': (opportunity.net_profit / 1000.0) * 100
            }
            
            df = pd.DataFrame([data])
            
            if self.opportunities_file.exists():
                df.to_csv(self.opportunities_file, mode='a', header=False, index=False)
            else:
                df.to_csv(self.opportunities_file, index=False)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to save opportunity: {e}")
            return False
    
    def get_price_history(self, exchange: Optional[str] = None, 
                         symbol: Optional[str] = None, 
                         hours: int = 24) -> pd.DataFrame:
        """Retrieve price history from CSV."""
        try:
            if not self.prices_file.exists():
                return pd.DataFrame()
            
            df = pd.read_csv(self.prices_file)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            # Filter by time
            cutoff = datetime.now() - timedelta(hours=hours)
            df = df[df['timestamp'] >= cutoff]
            
            # Filter by exchange/symbol if specified
            if exchange:
                df = df[df['exchange'] == exchange]
            if symbol:
                df = df[df['symbol'] == symbol]
            
            return df.sort_values('timestamp')
            
        except Exception as e:
            self.logger.error(f"Failed to read price history: {e}")
            return pd.DataFrame()
    
    def get_opportunities_history(self, hours: int = 24, 
                                profitable_only: bool = False) -> pd.DataFrame:
        """Retrieve arbitrage opportunities history."""
        try:
            if not self.opportunities_file.exists():
                return pd.DataFrame()
            
            df = pd.read_csv(self.opportunities_file)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            # Filter by time
            cutoff = datetime.now() - timedelta(hours=hours)
            df = df[df['timestamp'] >= cutoff]
            
            # Filter profitable only
            if profitable_only:
                df = df[df['is_profitable'] == True]
            
            return df.sort_values('timestamp')
            
        except Exception as e:
            self.logger.error(f"Failed to read opportunities: {e}")
            return pd.DataFrame()
    
    def get_stats_summary(self, hours: int = 24) -> Dict[str, Any]:
        """Get summary statistics for recent activity."""
        try:
            opportunities = self.get_opportunities_history(hours=hours)
            prices = self.get_price_history(hours=hours)
            
            if opportunities.empty:
                return {'total_opportunities': 0, 'profitable_count': 0}
            
            profitable = opportunities[opportunities['is_profitable'] == True]
            
            stats = {
                'period_hours': hours,
                'total_opportunities': len(opportunities),
                'profitable_count': len(profitable),
                'profitability_rate': len(profitable) / len(opportunities) * 100 if len(opportunities) > 0 else 0,
                'avg_gap': opportunities['percentage_diff'].mean(),
                'max_gap': opportunities['percentage_diff'].max(),
                'avg_profit': profitable['net_profit'].mean() if len(profitable) > 0 else 0,
                'max_profit': profitable['net_profit'].max() if len(profitable) > 0 else 0,
                'price_checks': len(prices)
            }
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Failed to generate stats: {e}")
            return {'error': str(e)}
    
    def cleanup_old_data(self) -> bool:
        """Remove data older than retention period."""
        try:
            cutoff = datetime.now() - timedelta(days=self.max_days_history)
            cutoff_iso = cutoff.isoformat()
            
            # Clean price history
            if self.prices_file.exists():
                df = pd.read_csv(self.prices_file)
                df = df[df['timestamp'] >= cutoff_iso]
                df.to_csv(self.prices_file, index=False)
                
            # Clean opportunities
            if self.opportunities_file.exists():
                df = pd.read_csv(self.opportunities_file)
                df = df[df['timestamp'] >= cutoff_iso]
                df.to_csv(self.opportunities_file, index=False)
                
            self.logger.info(f"Cleaned data older than {self.max_days_history} days")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to cleanup old data: {e}")
            return False
    
    def save_runtime_config(self, config_data: Dict[str, Any]) -> bool:
        """Save runtime configuration."""
        try:
            with open(self.config_file, 'w') as f:
                json.dump(config_data, f, indent=2, default=str)
            return True
        except Exception as e:
            self.logger.error(f"Failed to save runtime config: {e}")
            return False
    
    def load_runtime_config(self) -> Dict[str, Any]:
        """Load runtime configuration."""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r') as f:
                    return json.load(f)
            return {}
        except Exception as e:
            self.logger.error(f"Failed to load runtime config: {e}")
            return {}
    
    def export_data(self, output_dir: str, format: str = 'csv') -> bool:
        """Export all data to specified directory."""
        try:
            output_path = Path(output_dir)
            output_path.mkdir(exist_ok=True)
            
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            if format.lower() == 'csv':
                # Copy CSV files
                if self.prices_file.exists():
                    prices_out = output_path / f'price_history_{timestamp}.csv'
                    pd.read_csv(self.prices_file).to_csv(prices_out, index=False)
                
                if self.opportunities_file.exists():
                    opps_out = output_path / f'opportunities_{timestamp}.csv'
                    pd.read_csv(self.opportunities_file).to_csv(opps_out, index=False)
                    
            elif format.lower() == 'json':
                # Export as JSON
                data = {
                    'export_timestamp': timestamp,
                    'price_history': self.get_price_history(hours=24*30).to_dict('records'),
                    'opportunities': self.get_opportunities_history(hours=24*30).to_dict('records'),
                    'stats': self.get_stats_summary(hours=24*30)
                }
                
                export_file = output_path / f'arbitrage_data_{timestamp}.json'
                with open(export_file, 'w') as f:
                    json.dump(data, f, indent=2, default=str)
            
            self.logger.info(f"Data exported to {output_path} in {format} format")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to export data: {e}")
            return False