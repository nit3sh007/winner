# notifications/telegram_notifier.py
import logging
from datetime import datetime
from typing import Dict, Optional
import requests
from app_config import AppConfig

logger = logging.getLogger(__name__)

class TelegramNotifier:
    """Telegram notification handler for trading signals - Enhanced Version"""
    
    def __init__(self):
        self.enabled = AppConfig.TELEGRAM_ENABLED
        self.bot_token = AppConfig.TELEGRAM_BOT_TOKEN
        self.chat_id = AppConfig.TELEGRAM_CHAT_ID
        self.api_url = None
        
        if self.enabled:
            if not self.bot_token or not self.chat_id:
                logger.error("Telegram enabled but credentials missing in .env")
                self.enabled = False
            else:
                self.api_url = f"https://api.telegram.org/bot{self.bot_token}"
                logger.info("Telegram notifier initialized (synchronous mode)")
    
    def send_message(self, message: str, retry_count: int = 3):
        """Send message synchronously using requests library"""
        if not self.enabled:
            return False
        
        for attempt in range(retry_count):
            try:
                url = f"{self.api_url}/sendMessage"
                payload = {
                    'chat_id': self.chat_id,
                    'text': message,
                    'parse_mode': 'HTML'
                }
                
                response = requests.post(url, json=payload, timeout=10)
                
                if response.status_code == 200:
                    return True
                else:
                    logger.error(f"Telegram API error: {response.status_code} - {response.text}")
                    
            except requests.exceptions.Timeout:
                logger.warning(f"Telegram timeout (attempt {attempt + 1}/{retry_count})")
                if attempt < retry_count - 1:
                    continue
            except Exception as e:
                logger.error(f"Failed to send Telegram message: {e}")
                if attempt < retry_count - 1:
                    continue
        
        return False
    
    def format_signal_message(self, signal_data: Dict) -> str:
        """Format trading signal for Telegram - Updated design as requested"""
        try:
            signal_type = signal_data['signal_type']
            symbol = signal_data['symbol']
            price = signal_data['current_price']
            vwap = signal_data.get('vwap', None)  # Get VWAP value (now used as stoploss)
            timestamp = signal_data['timestamp']
            
            # Choose emoji and direction
            if signal_type == 'UPSIDE':
                emoji = "🟢"
                position = "LONG POSITION"
            elif signal_type == 'DOWNSIDE':
                emoji = "🔴"
                position = "SHORT POSITION"
            else:
                emoji = "⚪"
                position = "NEUTRAL"
            
            # Format timestamp in 12-hour format
            if hasattr(timestamp, 'strftime'):
                time_str = timestamp.strftime('%I:%M:%S %p')
            else:
                try:
                    if isinstance(timestamp, str):
                        from dateutil import parser
                        dt = parser.parse(timestamp)
                        time_str = dt.strftime('%I:%M:%S %p')
                    else:
                        time_str = str(timestamp)
                except:
                    time_str = str(timestamp)
            
            # Format exactly as requested:
            # Line 1: "🟢 XRPUSDT"
            # Line 2: "💰 Price: $2.8102 | LONG POSITION"
            # Line 3: "📊 Stoploss: $4376.8938" (changed from VWAP)
            # Line 4: "⏰ 06:29:00 AM IST"
            message = f"{emoji} <b>{symbol}</b>\n"
            message += f"💰 Price: ${price:.4f} | {position}\n"
            message += f"📊 Stoploss Below: ${vwap:.4f}\n"  # Changed VWAP to Stoploss
            message += f"⏰ {time_str} IST"
            
            # Add TradingView link if enabled
            if AppConfig.TELEGRAM_INCLUDE_CHART_LINK:
                tv_symbol = symbol.replace('USDT', '')
                message += f"\n<a href='https://www.tradingview.com/chart/?symbol=BINANCE:{tv_symbol}USDT'>📊 View Chart</a>"
            
            return message.strip()
            
        except Exception as e:
            logger.error(f"Error formatting signal message: {e}")
            raise
    
    def format_signal_message_design2(self, signal_data: Dict) -> str:
        """DESIGN 2: Professional Trading Style with VWAP"""
        try:
            signal_type = signal_data['signal_type']
            symbol = signal_data['symbol']
            price = signal_data['current_price']
            vwap = signal_data.get('vwap', None)
            zlema = signal_data.get('zero_lag_ema', None)
            timestamp = signal_data['timestamp']
            
            if signal_type == 'UPSIDE':
                emoji = "📈"
                action = "LONG ENTRY"
                color = "🟢"
            elif signal_type == 'DOWNSIDE':
                emoji = "📉"
                action = "SHORT ENTRY"
                color = "🔴"
            else:
                emoji = "➡️"
                action = "NEUTRAL"
                color = "⚪"
            
            if hasattr(timestamp, 'strftime'):
                time_str = timestamp.strftime('%H:%M:%S')
            else:
                time_str = str(timestamp)
            
            # Calculate price vs VWAP difference
            vwap_diff = ""
            if vwap:
                diff_pct = ((price - vwap) / vwap) * 100
                vwap_diff = f" ({diff_pct:+.2f}%)"
            
            message = f"""
{emoji} <b>TRADE SIGNAL</b> {emoji}

{color} <b>{symbol}</b>
💰 Price: ${price:.4f}
📊 VWAP: ${vwap:.4f}{vwap_diff}
📈 ZL EMA: ${zlema:.4f}
🎯 Action: {action}
⏰ {time_str} IST
"""
            
            if AppConfig.TELEGRAM_INCLUDE_CHART_LINK:
                tv_symbol = symbol.replace('USDT', '')
                message += f"\n<a href='https://www.tradingview.com/chart/?symbol=BINANCE:{tv_symbol}USDT'>📊 Open Chart</a>"
            
            return message.strip()
            
        except Exception as e:
            logger.error(f"Error formatting signal message: {e}")
            raise
    
    def format_signal_message_design3(self, signal_data: Dict) -> str:
        """DESIGN 3: Compact Alert Style with VWAP"""
        try:
            signal_type = signal_data['signal_type']
            symbol = signal_data['symbol']
            price = signal_data['current_price']
            vwap = signal_data.get('vwap', None)
            timestamp = signal_data['timestamp']
            
            if signal_type == 'UPSIDE':
                emoji = "🚀"
                action = "BUY"
            elif signal_type == 'DOWNSIDE':
                emoji = "⚠️"
                action = "SELL"
            else:
                emoji = "⏸️"
                action = "HOLD"
            
            if hasattr(timestamp, 'strftime'):
                time_str = timestamp.strftime('%H:%M')
            else:
                time_str = str(timestamp)
            
            message = f"""
{emoji} <b>{action} ALERT</b>

<b>{symbol}</b> @ ${price:.4f}
📊 VWAP: ${vwap:.4f}
{time_str}
"""
            
            if AppConfig.TELEGRAM_INCLUDE_CHART_LINK:
                tv_symbol = symbol.replace('USDT', '')
                message += f"\n<a href='https://www.tradingview.com/chart/?symbol=BINANCE:{tv_symbol}USDT'>📊 Chart</a>"
            
            return message.strip()
            
        except Exception as e:
            logger.error(f"Error formatting signal message: {e}")
            raise
    
    def format_signal_message_design4(self, signal_data: Dict) -> str:
        """DESIGN 4: Detailed Professional with VWAP Analysis"""
        try:
            signal_type = signal_data['signal_type']
            symbol = signal_data['symbol']
            price = signal_data['current_price']
            vwap = signal_data.get('vwap', None)
            zlema = signal_data.get('zero_lag_ema', None)
            timestamp = signal_data['timestamp']
            market = signal_data.get('market_type', 'FUTURES')
            
            if signal_type == 'UPSIDE':
                emoji = "✅"
                action = "LONG POSITION"
                icon = "🔼"
            elif signal_type == 'DOWNSIDE':
                emoji = "🛑"
                action = "SHORT POSITION"
                icon = "🔽"
            else:
                emoji = "ℹ️"
                action = "NO POSITION"
                icon = "➖"
            
            if hasattr(timestamp, 'strftime'):
                time_str = timestamp.strftime('%H:%M:%S')
                date_str = timestamp.strftime('%d %b')
            else:
                time_str = str(timestamp)
                date_str = ""
            
            # Price positioning relative to VWAP
            position_vs_vwap = ""
            if vwap:
                diff_pct = ((price - vwap) / vwap) * 100
                if diff_pct > 0:
                    position_vs_vwap = f"📊 Above VWAP: +{diff_pct:.2f}%"
                else:
                    position_vs_vwap = f"📊 Below VWAP: {diff_pct:.2f}%"
            
            message = f"""
{emoji} <b>SIGNAL ALERT</b>

{icon} <b>{symbol}</b>
💰 Entry: ${price:.4f}
📊 VWAP: ${vwap:.4f}
📈 ZL EMA: ${zlema:.4f}
{position_vs_vwap}
🎯 Action: {action}
🏦 Market: {market}
🕐 Time: {time_str} ({date_str})
"""
            
            if AppConfig.TELEGRAM_INCLUDE_CHART_LINK:
                tv_symbol = symbol.replace('USDT', '')
                message += f"\n<a href='https://www.tradingview.com/chart/?symbol=BINANCE:{tv_symbol}USDT'>📊 Analyze on TradingView</a>"
            
            return message.strip()
            
        except Exception as e:
            logger.error(f"Error formatting signal message: {e}")
            raise
    
    def send_signal(self, signal_data: Dict):
        """Send trading signal notification"""
        if not self.enabled:
            return
        
        try:
            logger.info(f"Sending Telegram notification for {signal_data['symbol']}")
            
            # Using custom design (change to design2, design3, or design4 if preferred)
            message = self.format_signal_message(signal_data)
            
            success = self.send_message(message)
            
            if success:
                logger.info(f"✅ Telegram notification sent for {signal_data['symbol']} {signal_data['signal_type']}")
            else:
                logger.error(f"❌ Failed to send Telegram notification for {signal_data['symbol']}")
                
        except Exception as e:
            logger.error(f"Error in send_signal for {signal_data.get('symbol', 'UNKNOWN')}: {e}")
    
    def send_startup_message(self, symbols: list):
        """Send system startup notification"""
        if not self.enabled or not AppConfig.TELEGRAM_SEND_STARTUP_MESSAGE:
            return
        
        current_time = datetime.now().strftime('%I:%M:%S %p')
        symbols_str = ", ".join(symbols)
        
        message = f"""
🚀 <b>SYSTEM ONLINE</b>

✅ Trading Started
🕐 {current_time} IST
📊 Tracking: {symbols_str}
🏦 Market: {AppConfig.get_market_type_name()}
"""
        
        self.send_message(message.strip())
    
    def send_system_stopped(self):
        """Send system shutdown notification"""
        if not self.enabled:
            return
        
        current_time = datetime.now().strftime('%I:%M:%S %p')
        message = f"""
⏹️ <b>SYSTEM OFFLINE</b>

Trading Stopped
🕐 {current_time} IST
"""
        self.send_message(message.strip())
    
    def send_test_message(self):
        """Send test message to verify Telegram connection"""
        if not self.enabled:
            logger.warning("Telegram notifications are disabled")
            return False
        
        message = "👋<b> WELCOME </b>"
        
        try:
            success = self.send_message(message)
            if success:
                logger.info("Test message sent successfully")
            return success
        except Exception as e:
            logger.error(f"Test message failed: {e}")
            return False