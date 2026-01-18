# # trading/trading_config.py
# # Import AppConfig for fallback symbols and USE_FUTURES
# from app_config import AppConfig

# class TradingConfig:
#     """Configuration for autonomous trading engine"""
    
#     # ============================================================================
#     # AUTO-TRADING SETTINGS
#     # ============================================================================
    
#     # 🔥 MASTER SWITCH - Enable/Disable Auto-Trading
#     AUTO_START_ENGINE = True  # Set to False to disable automatic trading
    
#     # Confirmation settings
#     REQUIRE_MANUAL_START = False  # If True, engine won't auto-start (override AUTO_START_ENGINE)
    
#     # Safety delay before starting engine (seconds)
#     ENGINE_START_DELAY = 5  # Wait 5 seconds after data collection before starting engine
    
#     # ============================================================================
#     # MARKET SETTINGS
#     # ============================================================================
    
#     # Market settings - inherit from AppConfig
#     USE_FUTURES = AppConfig.USE_FUTURES
#     REALTIME_INTERVAL = AppConfig.REALTIME_INTERVAL



#     # Position Management
#     MAX_POSITIONS = 3                    # 3 concurrent positions
#     POSITION_SIZE_LOTS = 1.0            # Fixed 1 lot per trade
#     POSITION_SIZING = 'fixed_lots'      # Change from 'risk_based'

#     # Leverage & Margin
#     LEVERAGE = 5                         # 5x leverage
#     MARGIN_MODE = 'ISOLATED'            # Isolated margin mode

#     # Stop Loss & Take Profit (Percentage)
#     STOP_LOSS_PERCENTAGE = 2.0          # 2% SL
#     TAKE_PROFIT_PERCENTAGE = 4.0        # 4% TP

#     # Signal Reversal
#     AUTO_CLOSE_ON_SIGNAL_REVERSAL = True  # Already exists ✅
#         # ============================================================================
#     # ACCOUNT SETTINGS
#     # ============================================================================
    
#     # Account settings - will be set dynamically from Binance
#     INITIAL_BALANCE = None  # Will be set from Binance API
#     MIN_BALANCE = None      # Will be set from Binance API
    
#     # Balance settings
#     BALANCE_UPDATE_INTERVAL = 60  # seconds - how often to update balance
#     MIN_BALANCE_PERCENTAGE = 0.1  # 10% of initial balance as minimum
    
#     # ============================================================================
#     # RISK MANAGEMENT
#     # ============================================================================
    
#     # Risk per trade
#     RISK_PER_TRADE = 0.02   # 2% of account per trade
#     MAX_DAILY_LOSS = 0.05   # 5% max daily loss before stopping
#     MAX_POSITIONS = 3       # Maximum concurrent positions
#     MAX_DRAWDOWN = 0.10     # 10% max drawdown before emergency stop
    
#     # Daily limits
#     MAX_TRADES_PER_DAY = 10        # Maximum trades per day
#     MAX_LOSSES_IN_ROW = 3          # Stop after X consecutive losses
    
#     # ============================================================================
#     # POSITION SETTINGS
#     # ============================================================================
    
#     # Stop loss & take profit
#     STOP_LOSS_PERCENTAGE = 0.02   # 2% stop loss
#     TAKE_PROFIT_PERCENTAGE = 0.04 # 4% take profit (2:1 risk/reward)
    
#     # Trailing stop
#     TRAILING_STOP_ENABLED = True          # Enable trailing stop
#     TRAILING_STOP_PERCENTAGE = 0.01       # 1% trailing stop
#     TRAILING_STOP_ACTIVATION = 0.015      # Activate after 1.5% profit
    
#     # ============================================================================
#     # POSITION SIZING
#     # ============================================================================
    
#     # Position sizing method
#     POSITION_SIZING = 'risk_based'  # Options: 'risk_based', 'fixed', 'percentage'
    
#     # For risk-based sizing
#     RISK_AMOUNT_PER_TRADE = None  # Will be calculated as RISK_PER_TRADE * balance
    
#     # For fixed sizing
#     FIXED_POSITION_SIZE = 0.01    # Fixed size in base currency
    
#     # For percentage sizing
#     PERCENTAGE_OF_BALANCE = 0.1   # 10% of balance per trade
    
#     # Minimum position size (USDT)
#     MIN_POSITION_SIZE = 10        # Minimum $10 per trade
#     MAX_POSITION_SIZE = 1000      # Maximum $1000 per trade
    
#     # ============================================================================
#     # ORDER SETTINGS
#     # ============================================================================
    
#     # Order types
#     USE_MARKET_ORDERS = True              # Use market orders for entries
#     USE_LIMIT_ORDERS_FOR_EXITS = False    # Use limit orders for exits
    
#     # Slippage protection
#     LIMIT_ORDER_SLIPPAGE = 0.001  # 0.1% slippage for limit orders
#     MAX_SLIPPAGE_TOLERANCE = 0.005 # 0.5% max slippage before rejecting order
    
#     # Order timeout
#     ORDER_TIMEOUT = 30  # seconds to wait for order fill
    
#     # ============================================================================
#     # SIGNAL FILTERING
#     # ============================================================================
    
#     # Signal validation
#     MIN_SIGNAL_STRENGTH = 0.0     # Minimum diff percentage to consider signal
#     IGNORE_WEAK_SIGNALS = False   # Filter out signals below threshold
    
#     # Signal cooldown
#     SIGNAL_COOLDOWN_ENABLED = True   # Prevent rapid signal changes
#     SIGNAL_COOLDOWN_SECONDS = 60     # Wait 60 seconds between signals for same symbol
    
#     # ============================================================================
#     # TRADING HOURS
#     # ============================================================================
    
#     # Trading hours (optional restriction)
#     ENABLE_TRADING_HOURS = False
#     TRADING_START_HOUR = 6
#     TRADING_START_MINUTE = 30
#     TRADING_END_HOUR = 23
#     TRADING_END_MINUTE = 30
    
#     # ============================================================================
#     # SAFETY FEATURES
#     # ============================================================================
    
#     # Circuit breakers
#     ENABLE_CIRCUIT_BREAKER = True      # Emergency stop on extreme conditions
#     CIRCUIT_BREAKER_LOSS_THRESHOLD = 0.05  # 5% loss triggers circuit breaker
    
#     # Error handling
#     EMERGENCY_STOP_ON_ERROR = True     # Stop trading on critical errors
#     MAX_API_ERRORS = 3                 # Stop after X consecutive API errors
#     RETRY_FAILED_ORDERS = True         # Retry failed orders
#     MAX_ORDER_RETRIES = 2              # Maximum order retry attempts
    
#     # Position monitoring
#     CHECK_POSITIONS_INTERVAL = 5       # Check positions every 5 seconds
#     AUTO_CLOSE_ON_SIGNAL_REVERSAL = True  # Close position on opposite signal
    
#     # ============================================================================
#     # LOGGING & MONITORING
#     # ============================================================================
    
#     # Logging
#     LOG_TRADES = True
#     LOG_POSITION_UPDATES = True
#     LOG_ORDER_DETAILS = True
#     LOG_BALANCE_CHANGES = True
    
#     # Web dashboard
#     DASHBOARD_REFRESH_INTERVAL = 5  # seconds
    
#     # Performance tracking
#     TRACK_PERFORMANCE_METRICS = True
#     SAVE_TRADE_HISTORY = True
    
#     # ============================================================================
#     # TELEGRAM NOTIFICATIONS
#     # ============================================================================
    
#     # Trade notifications
#     NOTIFY_ON_TRADE_OPEN = True       # Notify when opening position
#     NOTIFY_ON_TRADE_CLOSE = True      # Notify when closing position
#     NOTIFY_ON_STOP_LOSS = True        # Notify when stop loss hit
#     NOTIFY_ON_TAKE_PROFIT = True      # Notify when take profit hit
#     NOTIFY_ON_ENGINE_START = True     # Notify when engine starts
#     NOTIFY_ON_ENGINE_STOP = True      # Notify when engine stops
#     NOTIFY_ON_ERROR = True            # Notify on errors
    
#     # Daily summary
#     SEND_DAILY_SUMMARY = True         # Send end-of-day summary
#     DAILY_SUMMARY_HOUR = 23           # Hour to send daily summary (24h format)
#     DAILY_SUMMARY_MINUTE = 55         # Minute to send daily summary
    
#     # ============================================================================
#     # HELPER METHODS
#     # ============================================================================
    
#     @classmethod
#     def get_market_type_name(cls):
#         """Get human-readable market type name"""
#         return "FUTURES" if cls.USE_FUTURES else "SPOT"
    
#     @classmethod
#     def is_auto_trading_enabled(cls):
#         """Check if auto-trading is enabled"""
#         if cls.REQUIRE_MANUAL_START:
#             return False
#         return cls.AUTO_START_ENGINE
    
#     @classmethod
#     def get_config_summary(cls):
#         """Get configuration summary for logging"""
#         return {
#             'auto_trading': cls.is_auto_trading_enabled(),
#             'market_type': cls.get_market_type_name(),
#             'risk_per_trade': f"{cls.RISK_PER_TRADE*100}%",
#             'max_positions': cls.MAX_POSITIONS,
#             'stop_loss': f"{cls.STOP_LOSS_PERCENTAGE*100}%",
#             'take_profit': f"{cls.TAKE_PROFIT_PERCENTAGE*100}%",
#             'trailing_stop': cls.TRAILING_STOP_ENABLED,
#             'position_sizing': cls.POSITION_SIZING,
#             'use_market_orders': cls.USE_MARKET_ORDERS,
#             'max_daily_loss': f"{cls.MAX_DAILY_LOSS*100}%",
#             'circuit_breaker': cls.ENABLE_CIRCUIT_BREAKER
#         }
    
#     @classmethod
#     def validate_config(cls):
#         """Validate configuration settings"""
#         errors = []
#         warnings = []
        
#         # Check risk settings
#         if cls.RISK_PER_TRADE > 0.05:
#             warnings.append("⚠️ RISK_PER_TRADE > 5% - High risk!")
        
#         if cls.MAX_DAILY_LOSS > 0.10:
#             warnings.append("⚠️ MAX_DAILY_LOSS > 10% - Very high risk!")
        
#         if cls.STOP_LOSS_PERCENTAGE > cls.TAKE_PROFIT_PERCENTAGE:
#             warnings.append("⚠️ Stop loss > Take profit - Unfavorable risk/reward")
        
#         # Check position settings
#         if cls.MAX_POSITIONS > 5:
#             warnings.append("⚠️ MAX_POSITIONS > 5 - Managing many positions")
        
#         if cls.MAX_POSITIONS < 1:
#             errors.append("❌ MAX_POSITIONS must be at least 1")
        
#         # Check auto-trading
#         if cls.AUTO_START_ENGINE and not cls.REQUIRE_MANUAL_START:
#             warnings.append("🤖 Auto-trading ENABLED - Engine will start automatically")
        
#         if cls.REQUIRE_MANUAL_START:
#             warnings.append("✋ Manual start REQUIRED - Auto-trading disabled")
        
#         # Check safety features
#         if not cls.ENABLE_CIRCUIT_BREAKER:
#             warnings.append("⚠️ Circuit breaker DISABLED - No emergency stop")
        
#         if not cls.EMERGENCY_STOP_ON_ERROR:
#             warnings.append("⚠️ Emergency stop on error DISABLED")
        
#         return errors, warnings
    
#     @classmethod
#     def print_config(cls):
#         """Print configuration summary"""
#         print("="*70)
#         print("TRADING ENGINE CONFIGURATION")
#         print("="*70)
        
#         summary = cls.get_config_summary()
#         for key, value in summary.items():
#             print(f"  {key:.<30} {value}")
        
#         print("="*70)
        
#         errors, warnings = cls.validate_config()
        
#         if errors:
#             print("\n❌ CONFIGURATION ERRORS:")
#             for error in errors:
#                 print(f"  {error}")
        
#         if warnings:
#             print("\n⚠️  CONFIGURATION WARNINGS:")
#             for warning in warnings:
#                 print(f"  {warning}")
        
#         print("="*70)


# # Validate on import
# if __name__ == "__main__":
#     TradingConfig.print_config()




# trading/trading_config.py
"""
Trading Configuration - Updated for 3-Slot Signal Reversal System
"""
from app_config import AppConfig

class TradingConfig:
    """Configuration for autonomous trading engine"""
    
    # ============================================================================
    # AUTO-TRADING SETTINGS
    # ============================================================================
    
    AUTO_START_ENGINE = True
    REQUIRE_MANUAL_START = False
    ENGINE_START_DELAY = 5
    
    # ============================================================================
    # MARKET SETTINGS
    # ============================================================================
    
    USE_FUTURES = AppConfig.USE_FUTURES
    REALTIME_INTERVAL = AppConfig.REALTIME_INTERVAL
    
    # ============================================================================
    # POSITION MANAGEMENT (3-SLOT SYSTEM)
    # ============================================================================
    
    # 3-Slot Position System
    MAX_POSITIONS = 3                    # Maximum 3 concurrent positions
    POSITION_SIZING = 'fixed_lots'       # Use fixed lot sizing
    POSITION_SIZE_LOTS = 1.0             # 1 lot per trade (Binance contract size)
    
    # Leverage & Margin
    LEVERAGE = 5                         # 5x leverage (customizable)
    MARGIN_MODE = 'ISOLATED'             # Isolated margin mode
    
    # Stop Loss & Take Profit (Percentage-based)
    STOP_LOSS_PERCENTAGE = 2.0           # 2% stop loss
    TAKE_PROFIT_PERCENTAGE = 4.0         # 4% take profit (2:1 R:R)
    
    # Signal Reversal Strategy
    AUTO_CLOSE_ON_SIGNAL_REVERSAL = True # Close opposite position on signal
    ALLOW_SIGNAL_REVERSAL = True         # Enable signal reversal trading
    
    # ============================================================================
    # ACCOUNT SETTINGS
    # ============================================================================
    
    INITIAL_BALANCE = None
    MIN_BALANCE = None
    BALANCE_UPDATE_INTERVAL = 60
    MIN_BALANCE_PERCENTAGE = 0.1
    
    # ============================================================================
    # RISK MANAGEMENT
    # ============================================================================
    
    RISK_PER_TRADE = 0.02
    MAX_DAILY_LOSS = 0.05
    MAX_DRAWDOWN = 0.10
    
    # Daily limits
    MAX_TRADES_PER_DAY = 20              # Increased for reversal strategy
    MAX_LOSSES_IN_ROW = 3
    
    # Position limits
    MIN_POSITION_SIZE_USDT = 10          # Minimum $10 per trade
    MAX_POSITION_SIZE_USDT = 10000       # Maximum $10,000 per trade
    
    # ============================================================================
    # TRAILING STOP (Optional)
    # ============================================================================
    
    TRAILING_STOP_ENABLED = False        # Disabled for reversal strategy
    TRAILING_STOP_PERCENTAGE = 0.01
    TRAILING_STOP_ACTIVATION = 0.015
    
    # ============================================================================
    # ORDER SETTINGS
    # ============================================================================
    
    USE_MARKET_ORDERS = True
    USE_LIMIT_ORDERS_FOR_EXITS = False
    
    LIMIT_ORDER_SLIPPAGE = 0.001
    MAX_SLIPPAGE_TOLERANCE = 0.005
    ORDER_TIMEOUT = 30
    
    # ============================================================================
    # SIGNAL FILTERING
    # ============================================================================
    
    MIN_SIGNAL_STRENGTH = 0.0
    IGNORE_WEAK_SIGNALS = False
    
    # Disable cooldown for reversal strategy
    SIGNAL_COOLDOWN_ENABLED = False      # Allow immediate reversals
    SIGNAL_COOLDOWN_SECONDS = 0
    
    # ============================================================================
    # TRADING HOURS
    # ============================================================================
    
    ENABLE_TRADING_HOURS = False
    TRADING_START_HOUR = 6
    TRADING_START_MINUTE = 30
    TRADING_END_HOUR = 23
    TRADING_END_MINUTE = 30
    
    # ============================================================================
    # SAFETY FEATURES
    # ============================================================================
    
    ENABLE_CIRCUIT_BREAKER = True
    CIRCUIT_BREAKER_LOSS_THRESHOLD = 0.05
    
    EMERGENCY_STOP_ON_ERROR = True
    MAX_API_ERRORS = 3
    RETRY_FAILED_ORDERS = True
    MAX_ORDER_RETRIES = 2
    
    CHECK_POSITIONS_INTERVAL = 5
    
    # ============================================================================
    # LOGGING & MONITORING
    # ============================================================================
    
    LOG_TRADES = True
    LOG_POSITION_UPDATES = True
    LOG_ORDER_DETAILS = True
    LOG_BALANCE_CHANGES = True
    
    DASHBOARD_REFRESH_INTERVAL = 5
    
    TRACK_PERFORMANCE_METRICS = True
    SAVE_TRADE_HISTORY = True
    
    # ============================================================================
    # TELEGRAM NOTIFICATIONS
    # ============================================================================
    
    NOTIFY_ON_TRADE_OPEN = True
    NOTIFY_ON_TRADE_CLOSE = True
    NOTIFY_ON_STOP_LOSS = True
    NOTIFY_ON_TAKE_PROFIT = True
    NOTIFY_ON_SIGNAL_REVERSAL = True     # NEW: Notify on reversals
    NOTIFY_ON_ENGINE_START = True
    NOTIFY_ON_ENGINE_STOP = True
    NOTIFY_ON_ERROR = True
    
    SEND_DAILY_SUMMARY = True
    DAILY_SUMMARY_HOUR = 23
    DAILY_SUMMARY_MINUTE = 55
    
    # ============================================================================
    # HELPER METHODS
    # ============================================================================
    
    @classmethod
    def get_market_type_name(cls):
        return "FUTURES" if cls.USE_FUTURES else "SPOT"
    
    @classmethod
    def is_auto_trading_enabled(cls):
        if cls.REQUIRE_MANUAL_START:
            return False
        return cls.AUTO_START_ENGINE
    
    @classmethod
    def get_config_summary(cls):
        return {
            'auto_trading': cls.is_auto_trading_enabled(),
            'market_type': cls.get_market_type_name(),
            'max_positions': cls.MAX_POSITIONS,
            'position_sizing': cls.POSITION_SIZING,
            'lot_size': cls.POSITION_SIZE_LOTS,
            'leverage': f"{cls.LEVERAGE}x",
            'margin_mode': cls.MARGIN_MODE,
            'stop_loss': f"{cls.STOP_LOSS_PERCENTAGE}%",
            'take_profit': f"{cls.TAKE_PROFIT_PERCENTAGE}%",
            'signal_reversal': cls.ALLOW_SIGNAL_REVERSAL,
            'use_market_orders': cls.USE_MARKET_ORDERS,
            'max_daily_loss': f"{cls.MAX_DAILY_LOSS*100}%",
            'circuit_breaker': cls.ENABLE_CIRCUIT_BREAKER
        }
    
    @classmethod
    def validate_config(cls):
        errors = []
        warnings = []
        
        if cls.MAX_POSITIONS < 1 or cls.MAX_POSITIONS > 5:
            errors.append("❌ MAX_POSITIONS must be between 1-5")
        
        if cls.POSITION_SIZE_LOTS <= 0:
            errors.append("❌ POSITION_SIZE_LOTS must be > 0")
        
        if cls.LEVERAGE < 1 or cls.LEVERAGE > 125:
            warnings.append(f"⚠️ LEVERAGE {cls.LEVERAGE}x - Check if supported")
        
        if cls.STOP_LOSS_PERCENTAGE <= 0:
            errors.append("❌ STOP_LOSS_PERCENTAGE must be > 0")
        
        if cls.TAKE_PROFIT_PERCENTAGE <= 0:
            errors.append("❌ TAKE_PROFIT_PERCENTAGE must be > 0")
        
        if cls.STOP_LOSS_PERCENTAGE >= cls.TAKE_PROFIT_PERCENTAGE:
            warnings.append("⚠️ Stop loss >= Take profit - Poor risk/reward")
        
        if cls.ALLOW_SIGNAL_REVERSAL:
            warnings.append("🔄 Signal reversal ENABLED - Positions auto-close on opposite signal")
        
        if not cls.SIGNAL_COOLDOWN_ENABLED:
            warnings.append("⚡ Signal cooldown DISABLED - Immediate reversals allowed")
        
        if cls.AUTO_START_ENGINE and not cls.REQUIRE_MANUAL_START:
            warnings.append("🤖 Auto-trading ENABLED - Engine starts automatically")
        
        return errors, warnings
    
    @classmethod
    def print_config(cls):
        print("="*80)
        print("3-SLOT SIGNAL REVERSAL TRADING SYSTEM - CONFIGURATION")
        print("="*80)
        
        summary = cls.get_config_summary()
        for key, value in summary.items():
            print(f"  {key:.<35} {value}")
        
        print("="*80)
        
        errors, warnings = cls.validate_config()
        
        if errors:
            print("\n❌ CONFIGURATION ERRORS:")
            for error in errors:
                print(f"  {error}")
        
        if warnings:
            print("\n⚠️  CONFIGURATION WARNINGS:")
            for warning in warnings:
                print(f"  {warning}")
        
        print("="*80)


if __name__ == "__main__":
    TradingConfig.print_config()