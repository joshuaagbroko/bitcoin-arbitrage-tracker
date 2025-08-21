import os
import json
import random
import math
import time
from pathlib import Path
from typing import Dict, Any, Optional, List
from dotenv import load_dotenv

class Config:
    """Configuration manager for arbitrage monitor."""
    
    def __init__(self, config_path:str=None):
        # Load environment variables
        load_dotenv()
        
         # Set config file path
        if config_path:
            self.config_file = Path(config_path)
        else:
            self.config_file = Path(__file__).parent / "config.json"
            
        self._load_defaults()
        
    def _load_defaults(self):
        """Load default configuration from JSON file."""
        try:
            if self.config_file.exists():
                with open(self.config_file, 'r') as f:
                    self.defaults = json.load(f)
            else:
                self.defaults = self._get_fallback_config()
        except Exception:
            self.defaults = self._get_fallback_config()
    
    def _get_fallback_config(self) -> Dict[str, Any]:
        """Fallback configuration if JSON file fails."""
        return {
            "monitoring": {
                "price_check_interval": 60,
                "arbitrage_threshold": 1.0,
                "trading_symbol": "BTC/USDT"
            },
            "exchanges": {
                "binance": {"enabled": True},
                "coinbase": {"enabled": True}
            },
            "alerts": {
                "console_enabled": True,
                "email_enabled": False
            },
            "logging": {
                "level": "INFO"
            }
        }
    
    def get_enabled_exchanges(self) -> List[str]:
        """Return list of enabled exchange names."""
        enabled = []
        exchanges = self.get_config('exchanges', {})
        
        for name, config in exchanges.items():
            if config.get('enabled', False):
                enabled.append(name)
                
        return enabled
    
    def get_config(self, key: str=None, default: Any = None) -> Any:
        """Get configuration value with environment override."""
        if key is None:
            return self.defaults
        # Check environment variables first
        env_value = os.getenv(key.upper())
        if env_value is not None:
            return self._convert_type(env_value)
        
        # Check nested config
        keys = key.lower().split('.')
        value = self.defaults
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def _convert_type(self, value: str) -> Any:
        """Convert string environment variable to appropriate type."""
        # Boolean conversion
        if value.lower() in ('true', 'false'):
            return value.lower() == 'true'
        
        # Number conversion
        try:
            if '.' in value:
                return float(value)
            return int(value)
        except ValueError:
            pass
        
        return value
    
    # Exchange credentials
    @property
    def binance_credentials(self) -> Dict[str, str]:
        return {
            'apiKey': os.getenv('BINANCE_API_KEY', ''),
            'secret': os.getenv('BINANCE_SECRET', ''),
            'sandbox': False
        }
    @property
    def kucoin_credentials(self) -> Dict[str, str]:
        """Get KuCoin API credentials."""
        return self.get_config('credentials.kucoin', {})
    
    @property
    def coinbase_credentials(self) -> Dict[str, str]:
        return {
                'apiKey': os.getenv('COINBASE_API_KEY', ''),
                'secret': os.getenv('COINBASE_SECRET', ''),
                'passphrase': os.getenv('COINBASE_PASSPHRASE', ''),
                'sandbox': False
            }
    
    # Email settings
    @property
    def email_config(self) -> Dict[str, str]:
        return {
            'smtp_server': os.getenv('EMAIL_SMTP_SERVER', 'smtp.gmail.com'),
            'smtp_port': int(os.getenv('EMAIL_SMTP_PORT', '587')),
            'email': os.getenv('EMAIL_ADDRESS', ''),
            'password': os.getenv('EMAIL_PASSWORD', ''),
            'to_email': os.getenv('EMAIL_TO', '')
        }
    @property
    def is_demo_mode(self) -> bool:
        """Check if running in demo mode."""
        return self.get_config('demo_mode', False)

    def get_demo_price(self, exchange: str, symbol: str = "BTC/USDT") -> float:
        """Generate realistic demo prices with arbitrage opportunities."""
        # Base price that changes over time
        base_time = time.time()
        base_price = 43000 + (1000 * math.sin(base_time / 300))  # 5-minute cycle
        
        # Add smaller fluctuations
        micro_variation = 50 * math.sin(base_time / 30)  # 30-second micro changes
        
        # Exchange-specific spreads (this creates arbitrage opportunities)
        exchange_spreads = {
            'binance': random.uniform(-25, 45),     # Sometimes cheaper
            'kucoin': random.uniform(-35, 55),      # More volatile
            'coinbase': random.uniform(-15, 35)     # Generally higher (higher fees)
        }
        
        # Add some randomness for realism
        noise = random.uniform(-10, 10)
        
        final_price = base_price + micro_variation + exchange_spreads.get(exchange.lower(), 0) + noise
        return round(final_price, 2)

    def validate_credentials(self) -> Dict[str, bool]:
        """Validate if required credentials are present."""
        binance_valid = bool(self.binance_credentials['apiKey'] and 
                           self.binance_credentials['secret'])
        coinbase_valid = bool(self.coinbase_credentials['apiKey'] and 
                            self.coinbase_credentials['secret'] and
                            self.coinbase_credentials['passphrase'])
        
        return {
            'binance': binance_valid,
            'coinbase': coinbase_valid
        }
        
    def get(self, key: str = None, default: Any = None) -> Any:
        """Alias for get_config for backward compatibility."""
        return self.get_config(key, default)    

# Global config instance
config = Config()