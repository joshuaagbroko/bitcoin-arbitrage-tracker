import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from src.utils.logger import get_logger

@dataclass
class PriceAnalysis:
    """Price analysis results."""
    avg_price: float
    min_price: float
    max_price: float
    volatility: float
    trend: str  # 'up', 'down', 'stable'
    price_range: float
    samples_count: int

@dataclass
class SpreadAnalysis:
    """Price spread analysis between exchanges."""
    avg_spread: float
    max_spread: float
    min_spread: float
    spread_volatility: float
    positive_spread_pct: float  # % of time spread was positive
    avg_positive_spread: float

class PriceHistoryAnalyzer:
    """Analyzes historical price data for insights and patterns."""
    
    def __init__(self, data_manager):
        self.data_manager = data_manager
        self.logger = get_logger("data.history")
        
    def analyze_exchange_prices(self, exchange: str, symbol: str, hours: int = 24) -> Optional[PriceAnalysis]:
        """Analyze price history for a specific exchange."""
        try:
            df = self.data_manager.get_price_history(exchange=exchange, symbol=symbol, hours=hours)
            
            if df.empty or len(df) < 2:
                self.logger.warning(f"Insufficient data for {exchange} {symbol}")
                return None
            
            prices = df['price'].values
            
            # Basic statistics
            avg_price = np.mean(prices)
            min_price = np.min(prices)
            max_price = np.max(prices)
            price_range = max_price - min_price
            
            # Volatility (standard deviation as % of mean)
            volatility = (np.std(prices) / avg_price) * 100 if avg_price > 0 else 0
            
            # Trend analysis (simple linear regression slope)
            x = np.arange(len(prices))
            slope = np.polyfit(x, prices, 1)[0]
            
            if abs(slope) < avg_price * 0.001:  # Less than 0.1% change
                trend = 'stable'
            elif slope > 0:
                trend = 'up'
            else:
                trend = 'down'
            
            return PriceAnalysis(
                avg_price=avg_price,
                min_price=min_price,
                max_price=max_price,
                volatility=volatility,
                trend=trend,
                price_range=price_range,
                samples_count=len(prices)
            )
            
        except Exception as e:
            self.logger.error(f"Failed to analyze {exchange} prices: {e}")
            return None
    
    def analyze_price_spread(self, exchange1: str, exchange2: str, symbol: str, hours: int = 24) -> Optional[SpreadAnalysis]:
        """Analyze price spread between two exchanges."""
        try:
            df1 = self.data_manager.get_price_history(exchange=exchange1, symbol=symbol, hours=hours)
            df2 = self.data_manager.get_price_history(exchange=exchange2, symbol=symbol, hours=hours)
            
            if df1.empty or df2.empty:
                self.logger.warning(f"Insufficient data for spread analysis {exchange1}-{exchange2}")
                return None
            
            # Merge dataframes on nearest timestamps (within 1 minute)
            df1['timestamp_rounded'] = df1['timestamp'].dt.round('1min')
            df2['timestamp_rounded'] = df2['timestamp'].dt.round('1min')
            
            merged = pd.merge(df1, df2, on='timestamp_rounded', suffixes=('_1', '_2'))
            
            if len(merged) < 2:
                self.logger.warning(f"No matching timestamps for {exchange1}-{exchange2}")
                return None
            
            # Calculate spreads (exchange2 - exchange1)
            spreads = merged['price_2'] - merged['price_1']
            spread_pcts = (spreads / merged['price_1']) * 100
            
            # Analysis
            avg_spread = np.mean(spread_pcts)
            max_spread = np.max(spread_pcts)
            min_spread = np.min(spread_pcts)
            spread_volatility = np.std(spread_pcts)
            
            positive_spreads = spread_pcts[spread_pcts > 0]
            positive_spread_pct = len(positive_spreads) / len(spread_pcts) * 100
            avg_positive_spread = np.mean(positive_spreads) if len(positive_spreads) > 0 else 0
            
            return SpreadAnalysis(
                avg_spread=avg_spread,
                max_spread=max_spread,
                min_spread=min_spread,
                spread_volatility=spread_volatility,
                positive_spread_pct=positive_spread_pct,
                avg_positive_spread=avg_positive_spread
            )
            
        except Exception as e:
            self.logger.error(f"Failed to analyze spread {exchange1}-{exchange2}: {e}")
            return None
    
    def get_best_times_for_arbitrage(self, hours: int = 168) -> List[Dict[str, Any]]:
        """Identify time periods with historically high arbitrage opportunities."""
        try:
            opportunities = self.data_manager.get_opportunities_history(hours=hours, profitable_only=True)
            
            if opportunities.empty:
                return []
            
            # Add hour of day column
            opportunities['hour'] = pd.to_datetime(opportunities['timestamp']).dt.hour
            opportunities['day_of_week'] = pd.to_datetime(opportunities['timestamp']).dt.day_name()
            
            # Group by hour and analyze
            hourly_stats = []
            for hour in range(24):
                hour_data = opportunities[opportunities['hour'] == hour]
                if not hour_data.empty:
                    hourly_stats.append({
                        'hour': hour,
                        'count': len(hour_data),
                        'avg_profit': hour_data['net_profit'].mean(),
                        'avg_gap': hour_data['percentage_diff'].mean(),
                        'max_profit': hour_data['net_profit'].max()
                    })
            
            # Sort by average profit
            hourly_stats.sort(key=lambda x: x['avg_profit'], reverse=True)
            
            return hourly_stats[:5]  # Top 5 hours
            
        except Exception as e:
            self.logger.error(f"Failed to analyze best times: {e}")
            return []
    
    def detect_price_anomalies(self, exchange: str, symbol: str, hours: int = 24, threshold: float = 3.0) -> List[Dict[str, Any]]:
        """Detect price anomalies using standard deviation threshold."""
        try:
            df = self.data_manager.get_price_history(exchange=exchange, symbol=symbol, hours=hours)
            
            if df.empty or len(df) < 10:
                return []
            
            prices = df['price'].values
            mean_price = np.mean(prices)
            std_price = np.std(prices)
            
            anomalies = []
            for i, (idx, row) in enumerate(df.iterrows()):
                z_score = abs(row['price'] - mean_price) / std_price
                
                if z_score > threshold:
                    anomalies.append({
                        'timestamp': row['timestamp'],
                        'price': row['price'],
                        'z_score': z_score,
                        'deviation_pct': ((row['price'] - mean_price) / mean_price) * 100,
                        'type': 'spike' if row['price'] > mean_price else 'dip'
                    })
            
            return sorted(anomalies, key=lambda x: x['z_score'], reverse=True)
            
        except Exception as e:
            self.logger.error(f"Failed to detect anomalies: {e}")
            return []
    
    def calculate_correlation(self, exchange1: str, exchange2: str, symbol: str, hours: int = 24) -> Optional[float]:
        """Calculate price correlation between exchanges."""
        try:
            df1 = self.data_manager.get_price_history(exchange=exchange1, symbol=symbol, hours=hours)
            df2 = self.data_manager.get_price_history(exchange=exchange2, symbol=symbol, hours=hours)
            
            if df1.empty or df2.empty or len(df1) < 10 or len(df2) < 10:
                return None
            
            # Merge on rounded timestamps
            df1['timestamp_rounded'] = df1['timestamp'].dt.round('1min')
            df2['timestamp_rounded'] = df2['timestamp'].dt.round('1min')
            
            merged = pd.merge(df1, df2, on='timestamp_rounded', suffixes=('_1', '_2'))
            
            if len(merged) < 10:
                return None
            
            correlation = np.corrcoef(merged['price_1'], merged['price_2'])[0, 1]
            return correlation
            
        except Exception as e:
            self.logger.error(f"Failed to calculate correlation: {e}")
            return None
    
    def get_market_summary(self, symbol: str, hours: int = 24) -> Dict[str, Any]:
        """Get comprehensive market summary across all exchanges."""
        try:
            all_prices = self.data_manager.get_price_history(symbol=symbol, hours=hours)
            
            if all_prices.empty:
                return {'error': 'No price data available'}
            
            exchanges = all_prices['exchange'].unique()
            summary = {
                'symbol': symbol,
                'period_hours': hours,
                'exchanges': list(exchanges),
                'total_price_points': len(all_prices),
                'exchange_analysis': {},
                'spread_analysis': {},
                'correlations': {},
                'anomalies_detected': 0
            }
            
            # Analyze each exchange
            for exchange in exchanges:
                analysis = self.analyze_exchange_prices(exchange, symbol, hours)
                if analysis:
                    summary['exchange_analysis'][exchange] = {
                        'avg_price': round(analysis.avg_price, 2),
                        'volatility': round(analysis.volatility, 2),
                        'trend': analysis.trend,
                        'samples': analysis.samples_count
                    }
            
            # Spread analysis between exchanges
            if len(exchanges) >= 2:
                for i, ex1 in enumerate(exchanges):
                    for ex2 in exchanges[i+1:]:
                        spread = self.analyze_price_spread(ex1, ex2, symbol, hours)
                        if spread:
                            key = f"{ex1}-{ex2}"
                            summary['spread_analysis'][key] = {
                                'avg_spread_pct': round(spread.avg_spread, 3),
                                'max_spread_pct': round(spread.max_spread, 3),
                                'positive_spread_pct': round(spread.positive_spread_pct, 1)
                            }
                        
                        # Correlation
                        corr = self.calculate_correlation(ex1, ex2, symbol, hours)
                        if corr is not None:
                            summary['correlations'][key] = round(corr, 3)
            
            # Count anomalies across all exchanges
            total_anomalies = 0
            for exchange in exchanges:
                anomalies = self.detect_price_anomalies(exchange, symbol, hours)
                total_anomalies += len(anomalies)
            
            summary['anomalies_detected'] = total_anomalies
            
            return summary
            
        except Exception as e:
            self.logger.error(f"Failed to generate market summary: {e}")
            return {'error': str(e)}