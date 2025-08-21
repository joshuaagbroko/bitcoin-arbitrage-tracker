import os
from typing import Dict, Any, List
from datetime import datetime
from colorama import Fore, Back, Style, init
from tabulate import tabulate
from src.monitors.arbitrage_calculator import ArbitrageOpportunity
from src.utils.logger import get_logger
from src.utils.helpers import format_price, format_percentage

# Initialize colorama for cross-platform support
init(autoreset=True)

class ConsoleAlert:
    """Console-based alert system with formatted output."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = get_logger("alerts.console")
        self.enabled = config.get('alerts.console_enabled', True)
        self.clear_screen = config.get('alerts.clear_screen', True)
        self.show_header = True
        
    def display_opportunity(self, opportunity: ArbitrageOpportunity):
        """Display arbitrage opportunity in formatted console output."""
        
        if not self.enabled:
            return
        
        # Clear screen for fresh display
        if self.clear_screen:
            os.system('cls' if os.name == 'nt' else 'clear')
        
        # Display header
        if self.show_header:
            self._display_header()
        
        # Display opportunity details
        self._display_opportunity_table(opportunity)
        
        # Display risk assessment
        risk_info = self._get_risk_display(opportunity)
        if risk_info:
            print(risk_info)
        
        print("-" * 80)
    
    def _display_header(self):
        """Display application header."""
        header = f"""
{Fore.CYAN}{'='*80}
{Style.BRIGHT}          🚀 CRYPTO ARBITRAGE MONITOR 🚀          
{'='*80}{Style.RESET_ALL}
{Fore.YELLOW}Monitoring: BTC/USDT | Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{Style.RESET_ALL}
{Fore.GREEN}Press Ctrl+C to stop monitoring{Style.RESET_ALL}
"""
        print(header)
    
    def show_opportunity(self, opportunity):
        """Display arbitrage opportunity in console."""
        from src.monitors.arbitrage_calculator import ArbitrageCalculator
        calculator = ArbitrageCalculator(self.config)
        formatted = calculator.format_opportunity(opportunity)
        print(f"\n{formatted}\n")
        
    def _display_opportunity_table(self, opportunity: ArbitrageOpportunity):
        """Display opportunity in table format."""
        
        # Status styling
        if opportunity.is_profitable:
            status_color = Fore.GREEN
            status_icon = "🟢"
            status_text = "PROFITABLE"
        else:
            status_color = Fore.RED
            status_icon = "🔴"
            status_text = "NOT PROFITABLE"
        
        # Create opportunity table
        table_data = [
            ["Status", f"{status_color}{status_icon} {status_text}{Style.RESET_ALL}"],
            ["Gap Size", f"{format_percentage(opportunity.percentage_diff)} ({format_price(opportunity.absolute_diff)})"],
            ["Buy From", f"{Fore.BLUE}{opportunity.buy_exchange}{Style.RESET_ALL} @ {format_price(opportunity.buy_price)}"],
            ["Sell To", f"{Fore.BLUE}{opportunity.sell_exchange}{Style.RESET_ALL} @ {format_price(opportunity.sell_price)}"],
            ["Gross Profit", f"{Fore.YELLOW}{format_price(opportunity.gross_profit)}{Style.RESET_ALL}"],
            ["Net Profit", f"{status_color}{format_price(opportunity.net_profit)}{Style.RESET_ALL}"],
            ["Timestamp", opportunity.timestamp.strftime('%H:%M:%S')]
        ]
        
        print(f"\n{Style.BRIGHT}ARBITRAGE OPPORTUNITY DETECTED:{Style.RESET_ALL}")
        print(tabulate(table_data, headers=["Metric", "Value"], tablefmt="fancy_grid"))
    
    def _get_risk_display(self, opportunity: ArbitrageOpportunity) -> str:
        """Generate risk assessment display."""
        
        warnings = []
        
        # Gap size warnings
        if opportunity.percentage_diff > 5.0:
            warnings.append(f"{Fore.RED}⚠️  Unusually large gap - verify data accuracy{Style.RESET_ALL}")
        elif opportunity.percentage_diff > 2.0:
            warnings.append(f"{Fore.YELLOW}⚠️  Large gap - check for exchange issues{Style.RESET_ALL}")
        
        # Profit margin warnings
        profit_margin = (opportunity.net_profit / 1000.0) * 100
        if profit_margin < 0.5:
            warnings.append(f"{Fore.YELLOW}⚠️  Low profit margin after fees{Style.RESET_ALL}")
        
        # General execution warning
        warnings.append(f"{Fore.CYAN}ℹ️  Prices change rapidly - execute quickly{Style.RESET_ALL}")
        
        if warnings:
            return "\n" + "\n".join(warnings) + "\n"
        
        return ""
    
    def display_status(self, status: Dict[str, Any]):
        """Display monitoring status."""
        
        if not self.enabled:
            return
        
        connected_exchanges = status.get('connected_exchanges', 0)
        current_prices = status.get('current_prices', {})
        
        print(f"\n{Style.BRIGHT}MONITORING STATUS:{Style.RESET_ALL}")
        
        status_table = [
            ["Running", f"{Fore.GREEN}✓ Active{Style.RESET_ALL}" if status.get('is_running') else f"{Fore.RED}✗ Stopped{Style.RESET_ALL}"],
            ["Exchanges", f"{connected_exchanges} connected"],
            ["Symbol", status.get('monitoring_symbol', 'N/A')],
            ["Interval", f"{status.get('check_interval', 'N/A')} seconds"]
        ]
        
        print(tabulate(status_table, headers=["Parameter", "Value"], tablefmt="simple"))
        
        # Display current prices
        if current_prices:
            print(f"\n{Style.BRIGHT}CURRENT PRICES:{Style.RESET_ALL}")
            price_table = []
            
            for exchange, price in current_prices.items():
                if price:
                    price_table.append([exchange, format_price(price)])
                else:
                    price_table.append([exchange, f"{Fore.RED}Error{Style.RESET_ALL}"])
            
            print(tabulate(price_table, headers=["Exchange", "Price"], tablefmt="simple"))
    
    def display_no_opportunities(self):
        """Display message when no opportunities are found."""
        
        if not self.enabled:
            return
        
        print(f"\n{Fore.CYAN}ℹ️  No profitable opportunities detected{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}   Monitoring continues...{Style.RESET_ALL}")
    
    def show_startup_message(self, config):
        """Display startup message."""
        print("\n🚀 Arbitrage Monitor Started Successfully!")
        if config.is_demo_mode:
            print("🎭 Running in Demo Mode")
        else:
            print("💰 Running in Live Mode")
        print(f"📊 Monitoring {len(config.get_enabled_exchanges())} exchanges\n")

    
    def display_error(self, message: str):
        """Display error message."""
        
        if not self.enabled:
            return
        
        print(f"\n{Fore.RED}❌ ERROR: {message}{Style.RESET_ALL}")
    
    def display_summary(self, opportunities: List[ArbitrageOpportunity]):
        """Display summary of multiple opportunities."""
        
        if not self.enabled or not opportunities:
            return
        
        profitable = [op for op in opportunities if op.is_profitable]
        
        print(f"\n{Style.BRIGHT}SESSION SUMMARY:{Style.RESET_ALL}")
        summary_table = [
            ["Total Opportunities", len(opportunities)],
            ["Profitable", f"{Fore.GREEN}{len(profitable)}{Style.RESET_ALL}"],
            ["Not Profitable", f"{Fore.RED}{len(opportunities) - len(profitable)}{Style.RESET_ALL}"],
            ["Best Gap", f"{format_percentage(max(op.percentage_diff for op in opportunities))}" if opportunities else "N/A"],
            ["Best Profit", f"{format_price(max(op.net_profit for op in profitable))}" if profitable else "N/A"]
        ]
        
        print(tabulate(summary_table, headers=["Metric", "Value"], tablefmt="simple"))
        
    def show_shutdown_summary(self, stats: Dict[str, Any]):
        """Display shutdown summary statistics."""
        print("\n" + "="*60)
        print("🛑 ARBITRAGE MONITOR SHUTDOWN SUMMARY")
        print("="*60)
        
        uptime_hours = stats.get('uptime_hours', 0)
        opportunities = stats.get('opportunities_found', 0)
        profitable = stats.get('profitable_opportunities', 0)
        price_checks = stats.get('price_checks', 0)
        errors = stats.get('errors', 0)
        
        print(f"⏰ Uptime: {uptime_hours:.1f} hours")
        print(f"🔍 Price checks: {price_checks}")
        print(f"💰 Opportunities found: {opportunities}")
        print(f"🎯 Profitable opportunities: {profitable}")
        
        if opportunities > 0:
            success_rate = (profitable / opportunities) * 100
            print(f"📈 Success rate: {success_rate:.1f}%")
        
        print(f"⚠️  Errors encountered: {errors}")
        print("="*60)
        print("👋 Shutdown complete. Goodbye!")    