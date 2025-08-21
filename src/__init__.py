"""
Crypto Arbitrage Monitor

A Python application for monitoring cryptocurrency arbitrage opportunities
between multiple exchanges in real-time.
"""

__version__ = "1.0.0"
__author__ = "Arbitrage Monitor"
__description__ = "Real-time cryptocurrency arbitrage opportunity monitor"

# Main application components
from .main import ArbitrageMonitorApp

__all__ = ['ArbitrageMonitorApp']