from typing import Dict, Any, Optional, Tuple, List
from dataclasses import dataclass
from datetime import datetime
from src.utils.logger import get_logger
from src.utils.helpers import calculate_percentage_diff, calculate_absolute_diff, calculate_trading_fees

@dataclass
class ArbitrageOpportunity:
    """Data class for arbitrage opportunity information."""
    buy_exchange: str
    sell_exchange: str
    symbol: str
    buy_price: float
    sell_price: float
    absolute_diff: float
    percentage_diff: float
    gross_profit: float
    net_profit: float
    timestamp: datetime
    is_profitable: bool

class ArbitrageCalculator:
    """Calculate and analyze arbitrage opportunities between exchanges."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = get_logger("arbitrage.calculator")
        self.threshold = config.get('monitoring.arbitrage_threshold', 1.0)
        self.include_fees = config.get('risk.include_trading_fees', True)
        self.min_profit = config.get('risk.minimum_profit_threshold', 0.1)
        
    def analyze_prices(self, exchange1_name: str, price1: float, 
                      exchange2_name: str, price2: float,
                      exchange1_fees: float = 0.001, 
                      exchange2_fees: float = 0.001) -> Optional[ArbitrageOpportunity]:
        """Analyze prices between two exchanges for arbitrage opportunities."""
        
        if not all([price1, price2, price1 > 0, price2 > 0]):
            self.logger.warning("Invalid prices provided for arbitrage analysis")
            return None
        
        # Determine buy/sell exchanges (buy low, sell high)
        if price1 < price2:
            buy_exchange, buy_price = exchange1_name, price1
            sell_exchange, sell_price = exchange2_name, price2
            buy_fee, sell_fee = exchange1_fees, exchange2_fees
        else:
            buy_exchange, buy_price = exchange2_name, price2
            sell_exchange, sell_price = exchange1_name, price1
            buy_fee, sell_fee = exchange2_fees, exchange1_fees
        
        # Calculate differences
        abs_diff = calculate_absolute_diff(buy_price, sell_price)
        pct_diff = calculate_percentage_diff(buy_price, sell_price)
        
        # Calculate profit (assuming $1000 trade for example)
        trade_amount = 1000.0
        btc_amount = trade_amount / buy_price
        
        gross_profit = (sell_price - buy_price) * btc_amount
        
        # Calculate net profit after fees
        if self.include_fees:
            buy_fee_cost = calculate_trading_fees(trade_amount, buy_fee)
            sell_fee_cost = calculate_trading_fees(sell_price * btc_amount, sell_fee)
            net_profit = gross_profit - buy_fee_cost - sell_fee_cost
        else:
            net_profit = gross_profit
        
        # Determine if profitable
        is_profitable = (pct_diff >= self.threshold and 
                        net_profit >= self.min_profit)
        
        opportunity = ArbitrageOpportunity(
            buy_exchange=buy_exchange,
            sell_exchange=sell_exchange,
            symbol="BTC/USDT",
            buy_price=buy_price,
            sell_price=sell_price,
            absolute_diff=abs_diff,
            percentage_diff=pct_diff,
            gross_profit=gross_profit,
            net_profit=net_profit,
            timestamp=datetime.now(),
            is_profitable=is_profitable
        )
        
        if is_profitable:
            self.logger.info(f"Arbitrage opportunity found: {pct_diff:.2f}% gap")
        
        return opportunity
    
    def calculate_optimal_trade_size(self, opportunity: ArbitrageOpportunity, 
                                   max_investment: float = 10000.0) -> Dict[str, float]:
        """Calculate optimal trade size considering liquidity and fees."""
        
        # Simple calculation - in reality would need order book data
        btc_amount = max_investment / opportunity.buy_price
        expected_return = opportunity.net_profit * (max_investment / 1000.0)
        
        return {
            'max_investment_usd': max_investment,
            'btc_amount': btc_amount,
            'expected_return_usd': expected_return,
            'roi_percentage': (expected_return / max_investment) * 100
        }
    
    def get_risk_assessment(self, opportunity: ArbitrageOpportunity) -> Dict[str, Any]:
        """Assess risks associated with the arbitrage opportunity."""
        
        risk_level = "LOW"
        warnings = []
        
        # Gap size risk
        if opportunity.percentage_diff > 5.0:
            risk_level = "HIGH"
            warnings.append("Unusually large price gap - verify data accuracy")
        elif opportunity.percentage_diff > 2.0:
            risk_level = "MEDIUM"
            warnings.append("Large price gap - check for exchange issues")
        
        # Profit margin risk
        profit_margin = (opportunity.net_profit / 1000.0) * 100
        if profit_margin < 0.5:
            warnings.append("Low profit margin after fees")
        
        # Time sensitivity
        warnings.append("Prices may change rapidly - execute quickly")
        
        return {
            'risk_level': risk_level,
            'warnings': warnings,
            'profit_margin_percent': profit_margin,
            'estimated_execution_time': '2-5 minutes'
        }
    def find_opportunities(self, prices: Dict[str, Optional[float]], symbol: str = "BTC/USDT") -> List[ArbitrageOpportunity]:
        """Find arbitrage opportunities from multiple exchange prices."""
        opportunities = []
        
        # Filter out None prices and get valid exchanges
        valid_prices = {ex: price for ex, price in prices.items() if price is not None}
        exchanges = list(valid_prices.keys())
        
        if len(valid_prices) < 2:
            self.logger.warning("Not enough valid prices for arbitrage analysis")
            return opportunities
        
        # Compare all pairs of exchanges
        for i in range(len(exchanges)):
            for j in range(i + 1, len(exchanges)):
                exchange1 = exchanges[i]
                exchange2 = exchanges[j]
                price1 = valid_prices[exchange1]
                price2 = valid_prices[exchange2]
                
                # Use your existing analyze_prices method
                opportunity = self.analyze_prices(
                    exchange1_name=exchange1,
                    price1=price1,
                    exchange2_name=exchange2, 
                    price2=price2,
                    exchange1_fees=0.001,  # Default fees, could be configurable
                    exchange2_fees=0.001
                )
                
                if opportunity and opportunity.is_profitable:
                    opportunities.append(opportunity)
        
        if opportunities:
            self.logger.info(f"Found {len(opportunities)} profitable arbitrage opportunities")
        
        return opportunities
    def format_opportunity(self, opportunity: ArbitrageOpportunity) -> str:
        """Format arbitrage opportunity for display."""
        
        status = "🟢 PROFITABLE" if opportunity.is_profitable else "🔴 NOT PROFITABLE"
        
        return f"""
{status} - {opportunity.percentage_diff:.2f}% Gap
Buy:  {opportunity.buy_exchange} @ ${opportunity.buy_price:,.2f}
Sell: {opportunity.sell_exchange} @ ${opportunity.sell_price:,.2f}
Gross Profit: ${opportunity.gross_profit:.2f}
Net Profit: ${opportunity.net_profit:.2f} (after fees)
Time: {opportunity.timestamp.strftime('%H:%M:%S')}
""".strip()