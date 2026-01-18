# app_config.py - Real-time Trading Configuration
"""
Configuration for Real-time Crypto Trading System
Focus on live data processing and signal generation
"""

import os


class AppConfig:
    """Real-time Application Configuration"""
    
    # =============================================
    # MARKET SETTINGS
    # =============================================
    
    # Market Type: True for FUTURES, False for SPOT
    USE_FUTURES = True
    
    # =============================================
    # TRADING PAIRS CONFIGURATION
    # =============================================
    
    # Primary trading pairs for real-time analysis
    SYMBOLS = [
        'BTCUSDT',   # Bitcoin
        'ETHUSDT',   # Ethereum  
        'BNBUSDT',   # Binance Coin
        'XRPUSDT',   # Ripple
        'ADAUSDT',   # Cardano
        'SOLUSDT',   # Solana
        'DOGEUSDT',  # Dogecoin
        'SUIUSDT',   # Sui
    ]

    # =============================================
    # REAL-TIME DATA SETTINGS
    # =============================================
    
    # Real-time data interval
    REALTIME_INTERVAL = '1m'
    
    # Historical data window for indicator calculation (in periods)
    LOOKBACK_PERIODS = 100  # Number of candles to keep in memory
    
    # Data refresh rate (seconds)
    DATA_REFRESH_RATE = 1  # Update every 1 second (more frequent checks)
    
    # =============================================
    # SESSION FILTERING (Crypto Trading Hours)
    # =============================================
    
    # Enable/disable session-based signal filtering
    ENABLE_SESSION_FILTER = False
    
    # Trading session configuration (All times in IST)
    # Active period: 6:30 AM today → 5:30 AM next day (23 hours trading)
    # Blocked period: 5:30 AM → 6:30 AM (1 hour sideways market)
    SESSION_START_HOUR = 6        # Start hour (24-hour format)
    SESSION_START_MINUTE = 30     # Start minute
    SESSION_END_HOUR = 5          # End hour (next day if < start hour)
    SESSION_END_MINUTE = 30       # End minute

    # =============================================
    # TELEGRAM NOTIFICATIONS
    # =============================================
    
    # Telegram bot settings
    TELEGRAM_ENABLED = os.getenv('ENABLE_TELEGRAM_NOTIFICATIONS', 'False').lower() == 'true'
    TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '')
    TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID', '')
    
    # Notification settings
    TELEGRAM_SEND_STARTUP_MESSAGE = True
    TELEGRAM_SEND_SESSION_CHANGES = True
    TELEGRAM_INCLUDE_CHART_LINK = False  # Set to True if you want TradingView links
    TELEGRAM_SEND_HISTORICAL_SIGNALS = False  # Set to True if you want historical signals on Telegram

    # =============================================
    # TECHNICAL INDICATOR SETTINGS
    # =============================================
  
    # Maximum allowed difference percentage (signals above this will be filtered)
    MAX_DIFFERENCE_PERCENTAGE = 0.050
    
    # Enable/disable the difference filter
    ENABLE_DIFFERENCE_FILTER = False
    
    
    # Zero Lag EMA Length
    ZERO_LAG_LENGTH = 25
    
    # ZL Band Multiplier  
    ZL_BAND_MULTIPLIER = 0.7
    
    # Minimum periods required before generating signals
    MIN_PERIODS_FOR_SIGNALS = 100
    
    # =============================================
    # SIGNAL GENERATION SETTINGS
    # =============================================
    
    # Signal filtering
    FILTER_DUPLICATE_SIGNALS = False  # Avoid repeated signals
    SIGNAL_COOLDOWN_PERIODS = 5      # Periods to wait before next signal
    
    # =============================================
    # REAL-TIME OUTPUT SETTINGS
    # =============================================
    
    # Disable plotting for performance
    ENABLE_PLOTTING = False
    
    # Console output settings
    PRINT_SIGNALS = True           # Print signals to console
    PRINT_PRICE_UPDATES = True     # Print price updates
    DETAILED_SIGNAL_INFO = True    # Show detailed signal information
    
    # Data persistence
    SAVE_SIGNALS_TO_FILE = True    # Save signals to CSV
    SAVE_PRICE_DATA = True        # Don't save all price data (memory optimization)
    
    # =============================================
    # PERFORMANCE SETTINGS
    # =============================================
    
    # Memory management
    # 🔧 CRITICAL FIX: Increased from 200 to 1200
    # Explanation: VWAP needs cumulative data from session start (5:30 AM)
    # 18 hours × 60 minutes = 1,080 candles + buffer = 1,200 candles
    MAX_CANDLES_IN_MEMORY = 1400    # Maximum candles to keep per symbol
    
    # API rate limiting
    API_CALL_DELAY = 0.1          # Minimal delay for real-time operations
    
    # Threading settings
    USE_THREADING = True          # Enable multi-threading for multiple symbols
    MAX_WORKER_THREADS = 3        # Max threads for symbol processing
    
    # =============================================
    # LOGGING SETTINGS
    # =============================================
    
    # Logging level for real-time operations
    LOG_LEVEL = 'INFO'
    SAVE_LOGS = True

    # Reduce logging verbosity for performance
    VERBOSE_LOGGING = False
    
    # Signal logging
    LOG_SIGNALS_ONLY = False       # Only log signals, not regular updates
    
    @classmethod
    def get_market_type_name(cls):
        """Get human-readable market type name"""
        return "FUTURES" if cls.USE_FUTURES else "SPOT"
    
    @classmethod
    def get_session_info(cls):
        """Get trading session information"""
        if not cls.ENABLE_SESSION_FILTER:
            return "24/7 Trading (No session filter)"
        
        start_time = f"{cls.SESSION_START_HOUR:02d}:{cls.SESSION_START_MINUTE:02d}"
        end_time = f"{cls.SESSION_END_HOUR:02d}:{cls.SESSION_END_MINUTE:02d}"
        
        # Calculate blocked period
        blocked_start = end_time
        blocked_end = start_time
        
        return f"Active: {start_time} - {end_time} IST (Blocked: {blocked_start} - {blocked_end})"
    
    @classmethod
    def get_realtime_config_summary(cls):
        """Get summary of real-time configuration"""
        return {
            'market_type': cls.get_market_type_name(),
            'symbols': cls.SYMBOLS,
            'symbol_count': len(cls.SYMBOLS),
            'interval': cls.REALTIME_INTERVAL,
            'refresh_rate': cls.DATA_REFRESH_RATE,
            'lookback_periods': cls.LOOKBACK_PERIODS,
            'zero_lag_length': cls.ZERO_LAG_LENGTH,
            'plotting_enabled': cls.ENABLE_PLOTTING,
            'threading_enabled': cls.USE_THREADING,
            'session_filter': cls.get_session_info()
        }

class SignalConfig:
    """Signal generation and output configuration"""
    
    # Signal types
    SIGNAL_TYPES = {
        'BUY': 'UPSIDE',
        'SELL': 'DOWNSIDE', 
        'NEUTRAL': 'NO_SIGNAL'
    }
    
    # Output formats
    SIGNAL_OUTPUT_FORMAT = {
        'timestamp': True,
        'symbol': True,
        'signal_type': True,
        'current_price': True,
        'vwap': True,
        'zero_lag_ema': True,
        'percentage_diff': False
    }

class RealTimePresets:
    """Preset configurations for different trading styles"""
    
    @staticmethod
    def high_frequency_scalping():
        """Configuration for high-frequency scalping"""
        return {
            'DATA_REFRESH_RATE': 1,
            'ZERO_LAG_LENGTH': 15,
            'SIGNAL_COOLDOWN_PERIODS': 2,
            'LOOKBACK_PERIODS': 50
        }
    
    @staticmethod
    def moderate_trading():
        """Configuration for moderate frequency trading"""
        return {
            'DATA_REFRESH_RATE': 5,
            'ZERO_LAG_LENGTH': 25,
            'SIGNAL_COOLDOWN_PERIODS': 5,
            'LOOKBACK_PERIODS': 100
        }
    
    @staticmethod
    def conservative_signals():
        """Configuration for conservative signal generation"""
        return {
            'DATA_REFRESH_RATE': 10,
            'ZERO_LAG_LENGTH': 35,
            'SIGNAL_COOLDOWN_PERIODS': 10,
            'LOOKBACK_PERIODS': 150
        }

def validate_realtime_config():
    """Validate real-time configuration"""
    errors = []
    
    if AppConfig.DATA_REFRESH_RATE < 1:
        errors.append("DATA_REFRESH_RATE should be at least 1 second")
    
    if AppConfig.LOOKBACK_PERIODS < AppConfig.ZERO_LAG_LENGTH * 2:
        errors.append("LOOKBACK_PERIODS should be at least 2x ZERO_LAG_LENGTH")
    
    if AppConfig.MAX_CANDLES_IN_MEMORY < AppConfig.LOOKBACK_PERIODS:
        errors.append("MAX_CANDLES_IN_MEMORY should be >= LOOKBACK_PERIODS")
    
    if len(AppConfig.SYMBOLS) == 0:
        errors.append("SYMBOLS list cannot be empty")
    
    # Validate session times
    if AppConfig.ENABLE_SESSION_FILTER:
        if not (0 <= AppConfig.SESSION_START_HOUR <= 23):
            errors.append("SESSION_START_HOUR must be between 0-23")
        if not (0 <= AppConfig.SESSION_END_HOUR <= 23):
            errors.append("SESSION_END_HOUR must be between 0-23")
        if not (0 <= AppConfig.SESSION_START_MINUTE <= 59):
            errors.append("SESSION_START_MINUTE must be between 0-59")
        if not (0 <= AppConfig.SESSION_END_MINUTE <= 59):
            errors.append("SESSION_END_MINUTE must be between 0-59")
    
    return errors

# Auto-validate on import
if __name__ == "__main__":
    errors = validate_realtime_config()
    if errors:
        print("Real-time Configuration Errors:")
        for error in errors:
            print(f"  - {error}")
    else:
        print("Real-time configuration validated successfully!")
        
        summary = AppConfig.get_realtime_config_summary()
        print("\nReal-time Configuration Summary:")
        for key, value in summary.items():
            print(f"  {key}: {value}")