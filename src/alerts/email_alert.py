import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Any
from datetime import datetime, timedelta
from src.monitors.arbitrage_calculator import ArbitrageOpportunity
from src.utils.logger import get_logger
from src.utils.helpers import format_price, format_percentage

class EmailAlert:
    """Email notification system for arbitrage opportunities."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = get_logger("alerts.email")
        self.enabled = config.get('alerts', {}).get('email_enabled', False)
        
        # Email configuration
        email_config = config.get('email_config', {})
        self.smtp_server = email_config.get('smtp_server', 'smtp.gmail.com')
        self.smtp_port = email_config.get('smtp_port', 587)
        self.email_address = email_config.get('email', '')
        self.email_password = email_config.get('password', '')
        self.to_email = email_config.get('to_email', '')
        
        # Alert settings
        self.min_gap_for_email = config.get('alerts', {}).get('email_threshold', 2.0)
        self.rate_limit_seconds = config.get('alerts', {}).get('email_rate_limit', 300)
        self.last_sent = {}
        
    def send_opportunity_alert(self, opportunity: ArbitrageOpportunity) -> bool:
        """Send email alert for arbitrage opportunity."""
        if not self._should_send_email(opportunity):
            return False
        
        try:
            subject = self._create_subject(opportunity)
            body = self._create_email_body(opportunity)
            success = self._send_email(subject, body)
            
            if success:
                key = f"{opportunity.buy_exchange}_{opportunity.sell_exchange}"
                self.last_sent[key] = datetime.now()
                self.logger.info(f"Email alert sent for {opportunity.percentage_diff:.2f}% opportunity")
            
            return success
        except Exception as e:
            self.logger.error(f"Failed to send email alert: {e}")
            return False
    
    def _should_send_email(self, opportunity: ArbitrageOpportunity) -> bool:
        """Check if email should be sent."""
        if not self.enabled or not self._has_valid_config():
            return False
        
        if not opportunity.is_profitable or opportunity.percentage_diff < self.min_gap_for_email:
            return False
        
        # Rate limiting
        key = f"{opportunity.buy_exchange}_{opportunity.sell_exchange}"
        if key in self.last_sent:
            time_since = (datetime.now() - self.last_sent[key]).total_seconds()
            if time_since < self.rate_limit_seconds:
                return False
        
        return True
    
    def _has_valid_config(self) -> bool:
        """Check email config validity."""
        return bool(self.smtp_server and self.email_address and 
                   self.email_password and self.to_email)
    
    def _create_subject(self, opportunity: ArbitrageOpportunity) -> str:
        """Create email subject."""
        status = "🚀 PROFITABLE" if opportunity.is_profitable else "⚠️ OPPORTUNITY"
        return f"{status} Arbitrage: {opportunity.percentage_diff:.2f}% - ${opportunity.net_profit:.2f}"
    
    def _create_email_body(self, opportunity: ArbitrageOpportunity) -> str:
        """Create HTML email body."""
        profit_color = "#27ae60" if opportunity.net_profit > 0 else "#e74c3c"
        
        return f"""
        <html><body style="font-family: Arial, sans-serif; margin: 20px;">
            <div style="background: #2c3e50; color: white; padding: 20px; text-align: center;">
                <h1>🚀 Crypto Arbitrage Alert</h1>
                <p>{datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}</p>
            </div>
            
            <h2 style="color: {profit_color};">
                {'✅ PROFITABLE OPPORTUNITY' if opportunity.is_profitable else '❌ NOT PROFITABLE'}
            </h2>
            
            <table style="border-collapse: collapse; width: 100%; margin: 20px 0;">
                <tr><th style="border: 1px solid #ddd; padding: 12px; background: #f2f2f2;">Metric</th>
                    <th style="border: 1px solid #ddd; padding: 12px; background: #f2f2f2;">Value</th></tr>
                <tr><td style="border: 1px solid #ddd; padding: 12px;">Price Gap</td>
                    <td style="border: 1px solid #ddd; padding: 12px;">{opportunity.percentage_diff:.2f}%</td></tr>
                <tr><td style="border: 1px solid #ddd; padding: 12px;">Buy From</td>
                    <td style="border: 1px solid #ddd; padding: 12px;">{opportunity.buy_exchange} @ ${opportunity.buy_price:.2f}</td></tr>
                <tr><td style="border: 1px solid #ddd; padding: 12px;">Sell To</td>
                    <td style="border: 1px solid #ddd; padding: 12px;">{opportunity.sell_exchange} @ ${opportunity.sell_price:.2f}</td></tr>
                <tr><td style="border: 1px solid #ddd; padding: 12px;">Net Profit</td>
                    <td style="border: 1px solid #ddd; padding: 12px; color: {profit_color};">${opportunity.net_profit:.2f}</td></tr>
            </table>
            
            <div style="background: #fff3cd; border: 1px solid #ffeaa7; padding: 15px; margin: 20px 0;">
                <h3>⚠️ Risk Warning:</h3>
                <ul>
                    <li>Prices change rapidly - execute quickly</li>
                    <li>Consider transfer times between exchanges</li>
                    <li>Verify prices independently before trading</li>
                </ul>
            </div>
            
            <p style="font-size: 12px; color: #666;">
                Generated by Crypto Arbitrage Monitor | For informational purposes only
            </p>
        </body></html>
        """
    
    def _send_email(self, subject: str, body: str) -> bool:
        """Send email via SMTP."""
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = self.email_address
            msg["To"] = self.to_email
            
            msg.attach(MIMEText(body, "html"))
            
            context = ssl.create_default_context()
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls(context=context)
                server.login(self.email_address, self.email_password)
                server.send_message(msg)
            
            return True
        except Exception as e:
            self.logger.error(f"SMTP error: {e}")
            return False