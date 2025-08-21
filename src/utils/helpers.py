import time
from functools import wraps
from datetime import datetime
from typing import Dict, Any, Optional
from colorama import Fore, Style, init

# Initialize colorama for cross-platform colored output
init(autoreset=True)

def calculate_percentage_diff(price1: float, price2: float) -> float:
    """Calculate percentage difference between two prices."""
    if price1 == 0 or price2 == 0:
        return 0.0
    return abs(price1 - price2) / ((price1 + price2) / 2) * 100

def calculate_absolute_diff(price1: float, price2: float) -> float:
    """Calculate absolute difference between two prices."""
    return abs(price1 - price2)

def format_price(price: float, decimals: int = 2) -> str:
    """Format price with specified decimal places."""
    return f"${price:,.{decimals}f}"

def format_percentage(percentage: float, decimals: int = 2) -> str:
    """Format percentage with color coding."""
    color = Fore.RED if percentage > 1.0 else Fore.YELLOW if percentage > 0.5 else Fore.GREEN
    return f"{color}{percentage:.{decimals}f}%{Style.RESET_ALL}"

def get_timestamp() -> str:
    """Get formatted timestamp string."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def safe_get(data: Dict[str, Any], key: str, default: Any = None) -> Any:
    """Safely get value from dictionary with fallback."""
    try:
        return data.get(key, default)
    except (KeyError, TypeError, AttributeError):
        return default

def retry_on_failure(max_retries: int = 3, delay: float = 1.0):
    """Decorator factory for retrying function execution on failure with exponential backoff."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):  # Note the async here to support async functions
            for attempt in range(max_retries):
                try:
                    return await func(*args, **kwargs)  # Note the await here
                except Exception as e:
                    if attempt == max_retries - 1:
                        raise e
                    time.sleep(delay * (2 ** attempt))
        return wrapper
    return decorator
    
def is_valid_price(price: Optional[float]) -> bool:
    """Check if price is valid (not None, not zero, not negative)."""
    return price is not None and price > 0

def calculate_trading_fees(amount: float, fee_rate: float = 0.001) -> float:
    """Calculate trading fees for given amount."""
    return amount * fee_rate

def calculate_profit(buy_price: float, sell_price: float, amount: float, fee: float = 0.001) -> float:
    """Calculate profit after fees"""
    return (sell_price * (1 - fee) - buy_price * (1 + fee)) * amount