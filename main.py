# main.py - Interactive Flask-based Trading System
import logging
import sys
import os
import webbrowser
import threading
import time
from datetime import datetime


# Import Flask app


# main.py
from web import create_app, init_trading_system
# Instead of: from web.trading_app import create_app, init_trading_system
from app_config import AppConfig

def setup_logging():
    """Setup logging for the application"""
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    handlers = [logging.StreamHandler(sys.stdout)]
    
    os.makedirs('logs', exist_ok=True)
    
    log_filename = f'logs/trading_system_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'
    handlers.append(logging.FileHandler(log_filename))
    
    logging.basicConfig(
        level=logging.INFO,
        format=log_format,
        handlers=handlers
    )

logger = logging.getLogger(__name__)

def open_browser(host, port, delay=1.5):
    """Open browser after a short delay to ensure server is running"""
    def _open():
        time.sleep(delay)
        url = f'http://{host}:{port}/'
        logger.info(f"Opening browser to {url}")
        webbrowser.open(url)
    
    thread = threading.Thread(target=_open, daemon=True)
    thread.start()

def test_telegram_connection():
    """Test Telegram connection if enabled"""
    if not AppConfig.TELEGRAM_ENABLED:
        logger.info("Telegram notifications disabled")
        return
    
    try:
        from notifications.telegram_notifier import TelegramNotifier
        
        logger.info("Testing Telegram integration...")
        notifier = TelegramNotifier()
        
        if notifier.enabled:
            success = notifier.send_test_message()
            if success:
                logger.info("Telegram test successful - check your group for test message")
            else:
                logger.warning("Telegram test failed - check credentials in .env")
        else:
            logger.warning("Telegram notifier not enabled - check configuration")
    except Exception as e:
        logger.error(f"Telegram test error: {e}")



# ============================================================================
# ADD TO: main.py - Before starting the web app
# ============================================================================
# Add this section after Telegram test and before create_app()

def display_startup_config():
    """Display trading configuration at startup"""
    from trading.trading_config import TradingConfig
    
    logger.info("="*70)
    logger.info("TRADING ENGINE CONFIGURATION")
    logger.info("="*70)
    
    # Auto-trading status
    if TradingConfig.is_auto_trading_enabled():
        logger.info("🤖 AUTO-TRADING: ✅ ENABLED")
        logger.info("   → Engine will start automatically after data collection")
    else:
        logger.info("✋ AUTO-TRADING: ❌ DISABLED")
        if TradingConfig.REQUIRE_MANUAL_START:
            logger.info("   → Manual start required (REQUIRE_MANUAL_START = True)")
        else:
            logger.info("   → Set TradingConfig.AUTO_START_ENGINE = True to enable")
    
    logger.info("")
    
    # Market & Risk settings
    logger.info(f"📊 Market Type: {TradingConfig.get_market_type_name()}")
    logger.info(f"💰 Risk Per Trade: {TradingConfig.RISK_PER_TRADE*100}%")
    logger.info(f"🎯 Max Positions: {TradingConfig.MAX_POSITIONS}")
    logger.info(f"📉 Stop Loss: {TradingConfig.STOP_LOSS_PERCENTAGE*100}%")
    logger.info(f"📈 Take Profit: {TradingConfig.TAKE_PROFIT_PERCENTAGE*100}%")
    logger.info(f"🔄 Trailing Stop: {'✅ Enabled' if TradingConfig.TRAILING_STOP_ENABLED else '❌ Disabled'}")
    logger.info(f"🛡️ Max Daily Loss: {TradingConfig.MAX_DAILY_LOSS*100}%")
    logger.info(f"⚡ Circuit Breaker: {'✅ Enabled' if TradingConfig.ENABLE_CIRCUIT_BREAKER else '❌ Disabled'}")
    
    logger.info("="*70)
    
    # Validate configuration
    errors, warnings = TradingConfig.validate_config()
    
    if errors:
        logger.error("❌ CONFIGURATION ERRORS:")
        for error in errors:
            logger.error(f"   {error}")
        logger.info("="*70)
        return False
    
    if warnings:
        logger.warning("⚠️  CONFIGURATION WARNINGS:")
        for warning in warnings:
            logger.warning(f"   {warning}")
        logger.info("="*70)
    
    return True


# ============================================================================
# UPDATE YOUR MAIN.PY TO INCLUDE THIS
# ============================================================================

# Example integration:
if __name__ == '__main__':
    import logging
    from datetime import datetime
    import webbrowser
    import time
    
    # Setup logging
    log_filename = f"logs/trading_system_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_filename),
            logging.StreamHandler()
        ]
    )
    
    logger = logging.getLogger(__name__)
    
    logger.info("="*60)
    logger.info("Starting Interactive Crypto Trading System")
    logger.info("="*60)
    
    # Test Telegram (existing code)
    try:
        logger.info("Testing Telegram integration...")
        from notifications.telegram_notifier import TelegramNotifier
        from app_config import AppConfig
        
        if AppConfig.TELEGRAM_ENABLED:
            notifier = TelegramNotifier()
            notifier.send_test_message()
            logger.info("Telegram test successful - check your group for test message")
        else:
            logger.info("Telegram notifications disabled in config")
    except Exception as e:
        logger.warning(f"Telegram test failed: {e}")
    
    # 🆕 Display trading configuration
    logger.info("")
    if not display_startup_config():
        logger.error("Configuration validation failed! Please fix errors before starting.")
        exit(1)
    
    logger.info("")
    
    # Create and run Flask app (existing code)
    from web.trading_app import create_app, init_trading_system
    
    app, socketio = create_app()
    
    if app is None or socketio is None:
        logger.error("create_app() returned None - check trading_app.py")
        exit(1)
    
    init_trading_system()
    
    # Open browser
    logger.info("Opening browser to http://127.0.0.1:5000/")
    time.sleep(1)
    webbrowser.open('http://127.0.0.1:5000/')
    
    # Run Flask app
    socketio.run(app, host='127.0.0.1', port=5000, debug=False, allow_unsafe_werkzeug=True)


        

def main():
    """Application entry point"""
    try:
        # Setup logging
        setup_logging()
        
        logger.info("="*60)
        logger.info("Starting Interactive Crypto Trading System")
        logger.info("="*60)
        
        # Test Telegram if enabled
        test_telegram_connection()
        
        # Create Flask application and SocketIO instance
        result = create_app()
        
        # Check if create_app returned properly
        if result is None:
            logger.error("create_app() returned None - check trading_app.py")
            sys.exit(1)
        
        app, socketio = result
        
        # Initialize trading system
        init_trading_system()
        
        # Server configuration
        host = '127.0.0.1'
        port = 5000
        
        print("\n" + "="*60)
        print("INTERACTIVE CRYPTO TRADING SYSTEM")
        print("="*60)
        print(f"\nWeb Dashboard: http://{host}:{port}")
        print("\nSteps to get started:")
        print("   1. Authenticate with Binance API")
        print("   2. Select trading symbols")
        print("   3. Start scanning for signals")
        
        if AppConfig.TELEGRAM_ENABLED:
            print("\nTelegram notifications: ENABLED")
        else:
            print("\nTelegram notifications: DISABLED")
        
        if AppConfig.ENABLE_SESSION_FILTER:
            start_time = f"{AppConfig.SESSION_START_HOUR:02d}:{AppConfig.SESSION_START_MINUTE:02d}"
            end_time = f"{AppConfig.SESSION_END_HOUR:02d}:{AppConfig.SESSION_END_MINUTE:02d}"
            print(f"\nTrading Session: {start_time} - {end_time} IST")
        
        print("\nPress Ctrl+C to stop the system")
        print("="*60 + "\n")
        
        logger.info(f"Starting Flask server on http://{host}:{port}")
        
        # Open browser automatically
        open_browser(host, port)
        
        # Run Flask app with SocketIO
        socketio.run(app, host=host, port=port, debug=False)
        
    except KeyboardInterrupt:
        logger.info("System interrupted by user")
        print("\n\nTrading system stopped. Goodbye!")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        print(f"\nFatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()