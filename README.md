# 🚀 Crypto Arbitrage Monitor

A comprehensive Python application that monitors Bitcoin price differences between major cryptocurrency exchanges (Binance and Coinbase Pro) to identify profitable arbitrage opportunities in real-time.

## ✨ Features

- **Real-time Monitoring**: Concurrent API calls to multiple exchanges with configurable intervals
- **Arbitrage Detection**: Advanced price gap analysis with trading fee calculations
- **Multi-channel Alerts**: Colored console output and HTML email notifications
- **Historical Analysis**: Price tracking, trend analysis, and volatility calculations
- **Risk Management**: Profit/loss analysis with ROI calculations and risk assessment
- **Production Ready**: Graceful shutdown, error handling, and automatic data cleanup

## 📊 Supported Exchanges

- **Binance**: World's largest cryptocurrency exchange
- **Coinbase Pro**: Popular US-based cryptocurrency exchange
- *Extensible architecture for adding more exchanges*

## 🛠️ Installation

### Prerequisites

- Python 3.7 or higher
- Internet connection for exchange APIs
- Optional: Exchange API keys for enhanced features

### Quick Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/your-username/bitcoin-arbitrage-tracker.git
   cd bitcoin-arbitrage-tracker
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # Linux/macOS
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment (optional)**
   ```bash
   cp .env.example .env
   # Edit .env with your API keys (optional for price monitoring)
   ```

5. **Run the monitor**
   ```bash
   python run.py
   ```

## ⚙️ Configuration

### Environment Variables (.env)

```bash
# Exchange API Keys (Optional - for trading features)
BINANCE_API_KEY=your_binance_api_key
BINANCE_SECRET=your_binance_secret

COINBASE_API_KEY=your_coinbase_api_key
COINBASE_SECRET=your_coinbase_secret
COINBASE_PASSPHRASE=your_coinbase_passphrase

# Email Alerts (Optional)
EMAIL_SMTP_SERVER=smtp.gmail.com
EMAIL_SMTP_PORT=587
EMAIL_ADDRESS=your_email@gmail.com
EMAIL_PASSWORD=your_app_password
EMAIL_TO=recipient@gmail.com
```

### Configuration File (src/config/config.json)

```json
{
  "monitoring": {
    "price_check_interval": 30,
    "arbitrage_threshold": 1.0,
    "trading_symbol": "BTC/USDT"
  },
  "exchanges": {
    "binance": {"enabled": true, "trading_fee": 0.001},
    "coinbase": {"enabled": true, "trading_fee": 0.005}
  },
  "alerts": {
    "console_enabled": true,
    "email_enabled": false,
    "threshold_levels": {"low": 0.5, "medium": 1.0, "high": 2.0}
  }
}
```

## 🚀 Usage

### Basic Usage

```bash
# Start monitoring with default settings
python run.py

# Test mode with simulated data
python run.py --test-mode

# Custom configuration file
python run.py --config custom_config.json

# Verbose logging
python run.py --verbose
```

### Command Line Options

- `--test-mode`: Run with simulated data (no real API calls)
- `--config FILE`: Use custom configuration file
- `--verbose`: Enable detailed logging
- `--version`: Show version information
- `--help`: Show help message

## 📈 Sample Output

```
╔══════════════════════════════════════════════════════════════╗
║                 CRYPTO ARBITRAGE MONITOR                     ║
║                                                              ║
║  Find profitable price differences between cryptocurrency    ║
║  exchanges in real-time                                      ║
╚══════════════════════════════════════════════════════════════╝

📊 Monitoring: BTC/USDT
⏱️  Check Interval: 30 seconds
💰 Arbitrage Threshold: 1.0%

🚀 Starting arbitrage monitor...

┌─────────────────────────────────────────────────────────────┐
│                    ARBITRAGE OPPORTUNITY                     │
├─────────────────────────────────────────────────────────────┤
│ Time: 2025-08-13 14:30:15                                   │
│                                                             │
│ 💹 PRICES:                                                  │
│   Binance:     $65,432.10 USD                              │
│   Coinbase:    $65,789.45 USD                              │
│                                                             │
│ 💰 OPPORTUNITY:                                             │
│   Price Gap:   $357.35 (0.55%)                             │
│   Profit Est:  $345.20 (after fees)                        │
│   ROI:         0.53%                                        │
│                                                             │
│ ⚡ ACTION: BUY Binance → SELL Coinbase                      │
└─────────────────────────────────────────────────────────────┘
```

## 📁 Project Structure

```
bitcoin_arbitrage_tracker/
├── src/
│   ├── exchanges/          # Exchange API clients
│   ├── monitors/           # Price monitoring and arbitrage detection  
│   ├── alerts/             # Notification systems
│   ├── data/               # Data management and persistence
│   ├── config/             # Configuration management
│   ├── utils/              # Utility functions and helpers
│   └── main.py             # Core application orchestrator
├── data/                   # Historical data storage (CSV files)
├── logs/                   # Application logs
├── tests/                  # Unit and integration tests
├── requirements.txt        # Python dependencies
├── .env.example           # Environment variables template
├── run.py                 # Application entry point
└── README.md              # This file
```

## 🔧 Development

### Running Tests

```bash
# Run all tests
python -m pytest tests/

# Run specific test file
python -m pytest tests/test_exchanges.py

# Run with coverage
python -m pytest --cov=src tests/
```

### Code Style

```bash
# Format code
black src/

# Lint code
flake8 src/

# Type checking
mypy src/
```

## 📊 Data Management

### Historical Data

- Price history stored in CSV format (`data/price_history.csv`)
- Automatic cleanup after 30 days (configurable)
- Statistical analysis and trend detection
- Export capabilities for external analysis

### Logging

- Structured logging with rotation
- Multiple log levels (DEBUG, INFO, WARNING, ERROR)
- Separate log files for different components
- Performance metrics and error tracking

## ⚠️ Risk Disclaimer

**IMPORTANT**: This software is for educational and monitoring purposes only. 

- Cryptocurrency trading involves substantial risk
- Past performance does not guarantee future results
- API rate limits and exchange policies may affect functionality
- Always verify opportunities manually before trading
- Consider transaction fees, transfer times, and market volatility

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

- **Issues**: [GitHub Issues](https://github.com/your-username/bitcoin-arbitrage-tracker/issues)
- **Discussions**: [GitHub Discussions](https://github.com/your-username/bitcoin-arbitrage-tracker/discussions)
- **Email**: support@yourapp.com

## 🙏 Acknowledgments

- [CCXT](https://github.com/ccxt/ccxt) - Unified exchange API library
- [Pandas](https://pandas.pydata.org/) - Data analysis library
- [Colorama](https://github.com/tartley/colorama) - Console color formatting
- Exchange APIs: Binance, Coinbase Pro

---

**Happy Trading! 🚀**

*Remember: Only invest what you can afford to lose, and always do your own research.*
