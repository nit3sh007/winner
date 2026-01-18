# # web/trading_app.py - Flask Interactive Trading Dashboard with Trading Engine
# from flask import Flask, app, render_template, request, jsonify, session, redirect
# from flask_socketio import SocketIO, emit
# import logging
# import threading
# from datetime import datetime
# import os
# from datetime import timedelta
# import time    
# from functools import wraps

# # Import trading system components
# from auth.binance_auth import BinanceAuth
# from data.realtime_data_collector import RealTimeDataCollector
# from signals.realtime_signal_generator import SignalProcessor
# from app_config import AppConfig

# # Import new trading engine components
# from web.trading_routes import trading_bp, set_trading_engine
# from trading.trading_engine import TradingEngine
# from trading.trading_config import TradingConfig

# logger = logging.getLogger(__name__)

# # Global trading system state
# trading_system = {
#     'authenticated': False,
#     'auth': None,
#     'client': None,
#     'data_collector': None,
#     'signal_processor': None,
#     'trading_engine': None,  # NEW: Add trading engine
#     'running': False,
#     'selected_symbols': [],
#     'signals': [],
#     'start_time': None,
#     'account_info': None,
#     'main_thread': None,
#     'backfill_complete': False,
#     'trading_config': None  # NEW: Trading configuration
# }

# def require_auth(f):
#     """Decorator to require authentication for routes"""
#     @wraps(f)
#     def decorated_function(*args, **kwargs):
#         if not trading_system['authenticated']:
#             return redirect('/')
#         return f(*args, **kwargs)
#     return decorated_function

# def create_app():
#     """Create and configure Flask application"""
#     app = Flask(__name__)
#     app.config['SECRET_KEY'] = os.urandom(24)
    
#     # Initialize SocketIO for real-time updates
#     socketio = SocketIO(app, cors_allowed_origins="*")
    
#     # Store socketio in app config for access from other modules
#     app.socketio = socketio
    
#     # ==================== PAGE ROUTES ====================
    
#     @app.route('/')
#     def auth_page():
#         """Authentication page"""
#         if trading_system['authenticated']:
#             return redirect('/symbols')
#         return render_template('auth.html')
    
#     @app.route('/symbols')
#     @require_auth
#     def symbols_page():
#         """Symbol selection page"""
#         return render_template('symbols.html')
    
#     @app.route('/dashboard')
#     @require_auth
#     def dashboard_page():
#         """Trading dashboard page"""
#         return render_template('dashboard.html')
    
#     @app.route('/trading_dashboard')  # Changed from '/trading'
#     @require_auth
#     def trading_dashboard_page():
#         """Trading engine dashboard page"""
#         return render_template('trading_dashboard.html')
    
#     @app.route('/index')
#     def index():
#         """Legacy index route - redirect to auth"""
#         return redirect('/')
    
#     # ==================== API ROUTES ====================
    
# # In web/trading_app.py, update the get_status function

#     @app.route('/api/status')
#     def get_status():
#         """Get current system status"""
#         status = {
#             'authenticated': trading_system['authenticated'],
#             'running': trading_system['running'],
#             'selected_symbols': trading_system['selected_symbols'],
#             'total_signals': len(trading_system['signals']),
#             'start_time': trading_system['start_time'].isoformat() if trading_system['start_time'] else None,
#             'account_type': trading_system.get('account_info', {}).get('accountType', 'Unknown') if trading_system['authenticated'] else None
#         }
        
#         # Add trading engine status if available
#         if trading_system['trading_engine']:
#             try:
#                 engine_status = trading_system['trading_engine'].get_status()
                
#                 # Fix: Access the correct keys from get_status()
#                 status['trading_engine'] = {
#                     'running': engine_status.get('running', False),
#                     'positions_count': engine_status.get('positions', 0),  # Already an integer
#                     'equity': engine_status.get('equity', 0.0),  # Direct access, no nested 'portfolio'
#                     'daily_pnl': engine_status.get('daily_pnl', 0.0)  # Direct access, no nested 'risk'
#                 }
#             except Exception as e:
#                 logger.error(f"Error getting trading engine status: {e}")
#                 status['trading_engine'] = {
#                     'running': False,
#                     'positions_count': 0,
#                     'equity': 0.0,
#                     'daily_pnl': 0.0,
#                     'error': str(e)
#                 }
        
#         return jsonify(status)


# # In web/trading_app.py, update the authenticate function:

#     @app.route('/api/authenticate', methods=['POST'])
#     def authenticate():
#         """Authenticate with Binance API"""
#         try:
#             logger.info("Authentication attempt...")
            
#             auth = BinanceAuth()
#             client = auth.authenticate()
#             account_info = auth.get_account_info()
            
#             trading_system['authenticated'] = True
#             trading_system['auth'] = auth
#             trading_system['client'] = client
#             trading_system['account_info'] = account_info
            
#             # Initialize trading configuration
#             trading_system['trading_config'] = TradingConfig()
            
#             logger.info("Authentication successful")
            
#             return jsonify({
#                 'success': True,
#                 'message': 'Authentication successful!',
#                 'account_type': account_info.get('accountType', 'Unknown'),
#                 'market_type': 'FUTURES' if AppConfig.USE_FUTURES else 'SPOT'
#             })
            
#         except Exception as e:
#             logger.error(f"Authentication failed: {e}")
#             return jsonify({
#                 'success': False,
#                 'message': f'Authentication failed: {str(e)}'
#             }), 400


#     @app.route('/api/symbols/available')
#     def get_available_symbols():
#         """Get list of available symbols"""
#         if not trading_system['authenticated']:
#             return jsonify({'error': 'Not authenticated'}), 401
        
#         try:
#             configured_symbols = AppConfig.SYMBOLS
            
#             if AppConfig.USE_FUTURES:
#                 exchange_info = trading_system['client'].futures_exchange_info()
#                 available_symbols = {s['symbol'] for s in exchange_info['symbols'] 
#                                 if s['status'] == 'TRADING' and s['symbol'].endswith('USDT')}
#             else:
#                 exchange_info = trading_system['client'].get_exchange_info()
#                 available_symbols = {s['symbol'] for s in exchange_info['symbols'] 
#                                 if s['status'] == 'TRADING' and s['symbol'].endswith('USDT')}
            
#             valid_symbols = [s for s in configured_symbols if s in available_symbols]
            
#             return jsonify({
#                 'popular': valid_symbols,
#                 'all': []
#             })
            
#         except Exception as e:
#             logger.error(f"Error fetching symbols: {e}")
#             return jsonify({'error': str(e)}), 500

#     @app.route('/api/symbols/select', methods=['POST'])
#     def select_symbols():
#         """Select symbols for trading"""
#         if not trading_system['authenticated']:
#             return jsonify({'error': 'Not authenticated'}), 401
        
#         data = request.get_json()
#         symbols = data.get('symbols', [])
        
#         if not symbols:
#             return jsonify({'error': 'No symbols selected'}), 400
        
#         trading_system['selected_symbols'] = symbols
#         logger.info(f"Selected symbols: {symbols}")
        
#         return jsonify({
#             'success': True,
#             'message': f'Selected {len(symbols)} symbols',
#             'symbols': symbols
#         })
    
#     @app.route('/api/trading/start', methods=['POST'])
#     def start_trading():
#         """Start the trading system with auto-start trading engine"""
#         if not trading_system['authenticated']:
#             return jsonify({'error': 'Not authenticated'}), 401
        
#         if not trading_system['selected_symbols']:
#             return jsonify({'error': 'No symbols selected'}), 400
        
#         if trading_system['running']:
#             return jsonify({'error': 'System already running'}), 400
        
#         if trading_system.get('main_thread') and trading_system['main_thread'].is_alive():
#             logger.warning("Start command received while previous thread is still shutting down.")
#             return jsonify({
#                 'success': False,
#                 'error': 'System is still shutting down. Please wait and try again.'
#             }), 409

#         try:
#             logger.info("Starting trading system with auto-trading engine...")
#             trading_system['running'] = True
#             trading_system['backfill_complete'] = False
#             trading_system['start_time'] = datetime.now()       

#             def run_trading_system():
#                 try:
#                     # ========================================================
#                     # STEP 1: Initialize Components
#                     # ========================================================
#                     logger.info("🔧 Initializing trading components...")
#                     data_collector = RealTimeDataCollector(
#                         trading_system['client'],
#                         use_futures=AppConfig.USE_FUTURES
#                     )
#                     signal_processor = SignalProcessor()
                    
#                     # Initialize trading engine
#                     logger.info("🔧 Initializing trading engine...")
#                     trading_engine = TradingEngine(
#                         trading_system['client'],
#                         signal_processor.signal_generator,
#                         trading_system['trading_config']
#                     )
                    
#                     # Set trading engine for web routes
#                     set_trading_engine(trading_engine)
                    
#                     trading_system['data_collector'] = data_collector
#                     trading_system['signal_processor'] = signal_processor
#                     trading_system['trading_engine'] = trading_engine
                    
#                     # ========================================================
#                     # STEP 2: Setup Signal Handlers
#                     # ========================================================
#                     signal_processor.signal_handlers.clear()
#                     logger.info("✅ Cleared existing signal handlers")
                    
#                     # Handler for historical signals (backfill)
#                     def historical_signal_handler(signal_data):
#                         """Handle historical backfilled signals"""
#                         if not trading_system['running']:
#                             return
                        
#                         trading_system['signals'].append(signal_data)
                        
#                         socketio.emit('new_signal', {
#                             'timestamp': signal_data['timestamp'].isoformat() if hasattr(signal_data['timestamp'], 'isoformat') else str(signal_data['timestamp']),
#                             'symbol': signal_data['symbol'],
#                             'signal_type': signal_data['signal_type'],
#                             'current_price': signal_data['current_price'],
#                             'vwap': signal_data['vwap'],
#                             'zero_lag_ema': signal_data['zero_lag_ema'],
#                             'percentage_diff': signal_data['percentage_diff'],
#                             'is_historical': True
#                         })
                        
#                         if AppConfig.TELEGRAM_SEND_HISTORICAL_SIGNALS and signal_processor.telegram_notifier:
#                             signal_processor.telegram_notifier.send_signal(signal_data)
#                             logger.info(f"📜 Historical signal sent to Telegram: {signal_data['symbol']} {signal_data['signal_type']} @ ${signal_data['current_price']:.4f}")
#                         else:
#                             logger.info(f"📜 Historical: {signal_data['symbol']} {signal_data['signal_type']} @ ${signal_data['current_price']:.4f}")
                    
#                     # Handler for REAL-TIME signals
#                     def realtime_signal_handler(signal_data):
#                         """Handle real-time signals - Display AND send to Telegram AND Trading Engine"""
#                         if not trading_system['running']:
#                             return
                        
#                         trading_system['signals'].append(signal_data)
                        
#                         # Emit to web dashboard
#                         socketio.emit('new_signal', {
#                             'timestamp': signal_data['timestamp'].isoformat() if hasattr(signal_data['timestamp'], 'isoformat') else str(signal_data['timestamp']),
#                             'symbol': signal_data['symbol'],
#                             'signal_type': signal_data['signal_type'],
#                             'current_price': signal_data['current_price'],
#                             'vwap': signal_data['vwap'],
#                             'zero_lag_ema': signal_data['zero_lag_ema'],
#                             'percentage_diff': signal_data['percentage_diff'],
#                             'is_historical': False
#                         })
                        
#                         # Send to Telegram
#                         if signal_processor.telegram_notifier:
#                             signal_processor.telegram_notifier.send_signal(signal_data)
                        
#                         logger.info(f"🔴 LIVE SIGNAL: {signal_data['symbol']} {signal_data['signal_type']} @ ${signal_data['current_price']:.4f}")
                        
#                         # 🆕 FORWARD SIGNAL TO TRADING ENGINE
#                         if trading_system['trading_engine'] and trading_system['trading_engine'].running:
#                             try:
#                                 # Get the dataframe from data collector
#                                 df = data_collector.get_latest_data(signal_data['symbol'])
#                                 if df is not None:
#                                     trading_system['trading_engine'].process_signal(
#                                         signal_data['symbol'], 
#                                         df, 
#                                         signal_data
#                                     )
#                             except Exception as e:
#                                 logger.error(f"Error forwarding signal to trading engine: {e}")
                    
#                     # Register historical handler during backfill
#                     signal_processor.add_signal_handler(historical_signal_handler)
                    
#                     # ========================================================
#                     # STEP 3: Send Startup Notification
#                     # ========================================================
#                     if signal_processor.telegram_notifier:
#                         signal_processor.telegram_notifier.send_startup_message(
#                             trading_system['selected_symbols']
#                         )
#                         logger.info("📱 System startup notification sent to Telegram")
                    
#                     # ========================================================
#                     # STEP 4: Backfill Historical Data
#                     # ========================================================
#                     if AppConfig.TELEGRAM_SEND_HISTORICAL_SIGNALS:
#                         logger.info("="*60)
#                         logger.info("🔄 BACKFILLING HISTORICAL SIGNALS (WITH TELEGRAM)")
#                         logger.info("="*60)
#                     else:
#                         logger.info("="*60)
#                         logger.info("🔄 BACKFILLING HISTORICAL SIGNALS (NO TELEGRAM)")
#                         logger.info("="*60)
                    
#                     if not trading_system['running']:
#                         logger.info("🛑 System stopped before backfill started.")
#                         return
                    
#                     now = datetime.now()
#                     session_start = now.replace(hour=5, minute=30, second=0, microsecond=0)
                    
#                     if now < session_start:
#                         session_start = session_start - timedelta(days=1)
                    
#                     total_historical = 0
#                     for symbol in trading_system['selected_symbols']:
#                         if not trading_system['running']:
#                             logger.info("🛑 Backfilling interrupted by stop command.")
#                             return
                        
#                         logger.info(f"Backfilling signals for {symbol}")
#                         historical_signals = signal_processor.backfill_historical_signals(
#                             trading_system['client'],
#                             [symbol],
#                             session_start
#                         )
#                         symbol_count = sum(len(signals) for signals in historical_signals.values())
#                         total_historical += symbol_count
#                         logger.info(f"✅ {symbol}: {symbol_count} historical signals")
                    
#                     if not trading_system['running']:
#                         logger.info("🛑 System stopped during backfill.")
#                         return
                    
#                     logger.info(f"✅ Total: {total_historical} historical signals")
#                     logger.info("="*60)
                    
#                     # ========================================================
#                     # STEP 5: Reset Tracking & Switch to Real-Time Handler
#                     # ========================================================
#                     signal_processor.signal_generator.reset_realtime_tracking()
#                     logger.info("✅ Signal tracking reset for real-time monitoring")
                    
#                     # Switch to real-time handler
#                     signal_processor.signal_handlers = [realtime_signal_handler]
#                     trading_system['backfill_complete'] = True
                    
#                     # ========================================================
#                     # STEP 6: Connect Data Collector Callbacks
#                     # ========================================================
#                     data_collector.add_signal_callback(signal_processor.process_signal_callback)
#                     data_collector.add_price_update_callback(signal_processor.process_price_update_callback)
                    
#                     # ========================================================
#                     # STEP 7: Start Real-Time Data Collection
#                     # ========================================================
#                     logger.info("="*60)
#                     logger.info("🔍 REAL-TIME MONITORING ACTIVE")
#                     logger.info("📱 Telegram notifications ENABLED")
#                     logger.info("="*60)
                    
#                     data_collector.start_realtime_collection(trading_system['selected_symbols'])
                    
#                     # Wait for data to stabilize
#                     logger.info("⏳ Waiting for data to stabilize (5 seconds)...")
#                     time.sleep(5)
                    
#                     # ========================================================
#                     # STEP 8: 🆕 AUTO-START TRADING ENGINE (IF ENABLED)
#                     # ========================================================
#                     if not trading_system['running']:
#                         logger.info("🛑 System stopped before engine start.")
#                         return
                    
#                     # Check if auto-start is enabled
#                     if not trading_system['trading_config'].is_auto_trading_enabled():
#                         logger.info("="*60)
#                         logger.info("✋ AUTO-TRADING DISABLED - Engine NOT started")
#                         logger.info("💡 To enable: Set TradingConfig.AUTO_START_ENGINE = True")
#                         logger.info("📊 System running in SIGNAL MONITORING mode only")
#                         logger.info("="*60)
                        
#                         # Continue with main loop (monitoring only)
#                         logger.info("✅ Signal monitoring active - manual trading engine start required")
                        
#                         while trading_system['running']:
#                             try:
#                                 time.sleep(1)
#                             except Exception as e:
#                                 logger.error(f"Error in main loop: {e}")
#                                 break
                        
#                         logger.info("🛑 Main monitoring loop exited")
#                         return
                    
#                     try:
#                         logger.info("="*60)
#                         logger.info("🚀 AUTO-STARTING TRADING ENGINE")
#                         logger.info("="*60)
                        
#                         # Set symbols for trading engine
#                         trading_system['trading_engine'].symbols = trading_system['selected_symbols']
                        
#                         # Start the trading engine
#                         trading_system['trading_engine'].start()
                        
#                         logger.info("✅ Trading engine started successfully!")
#                         logger.info(f"💰 Initial balance: ${trading_system['trading_engine'].account_manager.current_balance:.2f}")
#                         logger.info(f"📊 Monitoring {len(trading_system['selected_symbols'])} symbols")
#                         logger.info(f"🎯 Max positions: {trading_system['trading_config'].MAX_POSITIONS}")
#                         logger.info(f"🛡️ Risk per trade: {trading_system['trading_config'].RISK_PER_TRADE*100}%")
#                         logger.info("="*60)
                        
#                         # Note: No Telegram notification for auto-start (silent start)
#                         # Engine start is logged only, not broadcasted
                        
#                     except Exception as e:
#                         logger.error(f"❌ Failed to start trading engine: {e}")
#                         logger.error(f"System will continue with signal monitoring only")
#                         import traceback
#                         logger.error(traceback.format_exc())
                    
#                     # ========================================================
#                     # STEP 9: Main Monitoring Loop
#                     # ========================================================
#                     logger.info("✅ Full trading system active - monitoring for signals...")
                    
#                     while trading_system['running']:
#                         try:
#                             time.sleep(1)
#                         except Exception as e:
#                             logger.error(f"Error in main loop: {e}")
#                             break
                    
#                     logger.info("🛑 Main monitoring loop exited")

#                 except Exception as e:
#                     logger.error(f"Error in trading system: {e}")
#                     import traceback
#                     logger.error(traceback.format_exc())
#                 finally:
#                     if trading_system.get('main_thread') is threading.current_thread():
#                         logger.info("Trading thread finished.")
#                         trading_system['running'] = False
#                         trading_system['backfill_complete'] = False
#                         trading_system['main_thread'] = None

#             main_thread = threading.Thread(target=run_trading_system)
#             main_thread.start()
#             trading_system['main_thread'] = main_thread
            
#             return jsonify({
#                 'success': True,
#                 'message': 'Trading system started - Engine will auto-start after data collection'
#             })
            
#         except Exception as e:
#             logger.error(f"Error starting: {e}")
#             trading_system['running'] = False
#             return jsonify({'error': str(e)}), 500

#     @app.route('/api/trading/stop', methods=['POST'])
#     def stop_trading():
#         """Stop the trading system"""
#         if not trading_system['running']:
#             return jsonify({
#                 'success': True,
#                 'message': 'System already stopped'
#             })
        
#         try:
#             logger.info("🛑 Stop command received. Signaling trading system to halt...")
            
#             # Set running flag FIRST to prevent any new signals
#             trading_system['running'] = False
#             trading_system['backfill_complete'] = False
            
#             # NEW: Stop the trading engine
#             if trading_system.get('trading_engine'):
#                 trading_system['trading_engine'].stop()
#                 logger.info("✅ Trading engine stopped")
            
#             # Stop the signal processor IMMEDIATELY
#             if trading_system.get('signal_processor'):
#                 trading_system['signal_processor'].stop()
#                 logger.info("✅ SignalProcessor stopped - no more signals will be sent")
                
#                 # Clear any pending notifications
#                 if hasattr(trading_system['signal_processor'], 'telegram_notifier'):
#                     trading_system['signal_processor'].telegram_notifier = None
#                     logger.info("✅ Telegram notifier reference cleared")
            
#             # Stop data collection
#             if trading_system['data_collector']:
#                 trading_system['data_collector'].stop_collection()
#                 logger.info("✅ Data collector stopped")
            
#             # Wait for the main thread to finish
#             main_thread = trading_system.get('main_thread')
#             if main_thread is not None and main_thread.is_alive():
#                 logger.info("Waiting for main trading thread to stop...")
#                 main_thread.join(timeout=15)
                
#                 if main_thread.is_alive():
#                     logger.warning("⚠️ Main trading thread did not stop in time.")
#                 else:
#                     logger.info("✅ Main trading thread stopped successfully.")
            
#             # Send the system stopped notification (after everything is stopped)
#             if AppConfig.TELEGRAM_ENABLED:
#                 from notifications.telegram_notifier import TelegramNotifier
#                 notifier = TelegramNotifier()
#                 notifier.send_system_stopped()
#                 logger.info("📱 System stopped notification sent to Telegram")
            
#             # Clear references
#             trading_system['main_thread'] = None
#             trading_system['data_collector'] = None
#             trading_system['signal_processor'] = None
#             trading_system['trading_engine'] = None  # NEW: Clear trading engine reference
            
#             logger.info("✅ Trading system fully stopped.")
            
#             return jsonify({
#                 'success': True,
#                 'message': 'Trading system stopped'
#             })
            
#         except Exception as e:
#             logger.error(f"Error stopping trading system: {e}")
#             import traceback
#             logger.error(f"Traceback: {traceback.format_exc()}")
#             return jsonify({'error': str(e)}), 500
    
#     @app.route('/api/trading/engine/start', methods=['POST'])
#     @require_auth
#     def start_trading_engine():
#         """Start the autonomous trading engine"""
#         if not trading_system['trading_engine']:
#             return jsonify({'error': 'Trading engine not initialized'}), 400
        
#         # Check if engine is already running
#         if trading_system['trading_engine'].running:
#             return jsonify({'warning': 'Trading engine is already running'}), 200
        
#         try:
#             trading_system['trading_engine'].start()
#             logger.info("✅ Trading engine started")
#             return jsonify({'success': True, 'message': 'Trading engine started'})
#         except Exception as e:
#             logger.error(f"Error starting trading engine: {e}")
#             return jsonify({'error': str(e)}), 500
    
#     @app.route('/api/trading/engine/stop', methods=['POST'])
#     @require_auth
#     def stop_trading_engine():
#         """Stop the autonomous trading engine"""
#         if not trading_system['trading_engine']:
#             return jsonify({'error': 'Trading engine not initialized'}), 400
        
#         try:
#             trading_system['trading_engine'].stop()
#             logger.info("✅ Trading engine stopped")
#             return jsonify({'success': True, 'message': 'Trading engine stopped'})
#         except Exception as e:
#             logger.error(f"Error stopping trading engine: {e}")
#             return jsonify({'error': str(e)}), 500
    
#     @app.route('/api/trading/engine/emergency_stop', methods=['POST'])
#     @require_auth
#     def emergency_stop_trading_engine():
#         """Emergency stop the trading engine"""
#         if not trading_system['trading_engine']:
#             return jsonify({'error': 'Trading engine not initialized'}), 400
        
#         try:
#             trading_system['trading_engine'].emergency_stop()
#             logger.info("🚨 Emergency stop completed")
#             return jsonify({'success': True, 'message': 'Emergency stop completed'})
#         except Exception as e:
#             logger.error(f"Error during emergency stop: {e}")
#             return jsonify({'error': str(e)}), 500
    
#     @app.route('/api/trading/engine/status', methods=['GET'])
#     @require_auth
#     def get_trading_engine_status():
#         """Get detailed trading engine status"""
#         if not trading_system['trading_engine']:
#             return jsonify({'error': 'Trading engine not initialized'}), 400
        
#         try:
#             status = trading_system['trading_engine'].get_detailed_status()
#             return jsonify(status)
#         except Exception as e:
#             logger.error(f"Error getting trading engine status: {e}")
#             return jsonify({'error': str(e)}), 500
    
#     @app.route('/api/signals')
#     def get_signals():
#         """Get all generated signals"""
#         return jsonify({
#             'signals': [
#                 {
#                     'timestamp': s['timestamp'].isoformat() if hasattr(s['timestamp'], 'isoformat') else str(s['timestamp']),
#                     'symbol': s['symbol'],
#                     'signal_type': s['signal_type'],
#                     'current_price': s['current_price'],
#                     'vwap': s['vwap'],
#                     'zero_lag_ema': s['zero_lag_ema'],
#                     'percentage_diff': s['percentage_diff']
#                 }
#                 for s in trading_system['signals']
#             ]
#         })
    
#     @app.route('/api/signals/clear', methods=['POST'])
#     def clear_signals():
#         """Clear all signals"""
#         trading_system['signals'].clear()
#         logger.info("Signals cleared")
#         return jsonify({'success': True, 'message': 'Signals cleared'})
    
#     # ==================== SOCKETIO EVENTS ====================
    
#     @socketio.on('connect')
#     def handle_connect():
#         logger.info('Client connected')
#         emit('connection_response', {'status': 'connected'})
    
#     @socketio.on('disconnect')
#     def handle_disconnect():
#         logger.info('Client disconnected')
    
#     @socketio.on('request_status')
#     def handle_status_request():
#         status_data = {
#             'authenticated': trading_system['authenticated'],
#             'running': trading_system['running'],
#             'selected_symbols': trading_system['selected_symbols'],
#             'total_signals': len(trading_system['signals'])
#         }
        
#         # Add trading engine status if available
#         if trading_system['trading_engine']:
#             try:
#                 engine_status = trading_system['trading_engine'].get_status()
#                 status_data['trading_engine'] = {
#                     'running': engine_status.get('running', False),
#                     'positions_count': engine_status.get('positions', 0),
#                     'equity': engine_status.get('equity', 0.0),
#                     'daily_pnl': engine_status.get('daily_pnl', 0.0)
#                 }
#             except Exception as e:
#                 logger.error(f"Error in handle_status_request: {e}")
        
#         emit('status_update', status_data)
#     # Register the trading blueprint
#     app.register_blueprint(trading_bp)
    
#     return app, socketio  # ← CRITICAL: Must be indented 4 spaces (same as "app = Flask(__name__)")


# def init_trading_system():
#     """Initialize trading system state"""
#     logger.info("Trading system initialized and ready")
#     logger.info("Waiting for user authentication via web interface...")
    
#     if AppConfig.ENABLE_SESSION_FILTER:
#         start_time = f"{AppConfig.SESSION_START_HOUR:02d}:{AppConfig.SESSION_START_MINUTE:02d}"
#         end_time = f"{AppConfig.SESSION_END_HOUR:02d}:{AppConfig.SESSION_END_MINUTE:02d}"
        
#         blocked_start = end_time
#         blocked_end = start_time
        
#         logger.info("="*60)
#         logger.info("⏰ TRADING SESSION FILTER ACTIVE")
#         logger.info(f"✅ Active Hours: {start_time} - {end_time} IST")
#         logger.info(f"⏸️  Blocked Hours: {blocked_start} - {blocked_end} IST")
#         logger.info(f"🕐 Current Time: {datetime.now().strftime('%H:%M:%S')} IST")
        
#         now = datetime.now()
#         from signals.realtime_signal_generator import RealTimeSignalGenerator
#         temp_gen = RealTimeSignalGenerator()
#         if temp_gen.is_within_trading_session(now):
#             logger.info("✅ Currently IN trading session - signals will be generated")
#         else:
#             logger.info("⏸️  Currently OUTSIDE trading session - signals paused until next session")
#         logger.info("="*60)





# web/trading_app.py - Flask Interactive Trading Dashboard with Trading Engine
from flask import Flask, app, render_template, request, jsonify, session, redirect
from flask_socketio import SocketIO, emit
import logging
import threading
from datetime import datetime
import os
from datetime import timedelta
import time    
from functools import wraps

# Import trading system components
from auth.binance_auth import BinanceAuth
from data.realtime_data_collector import RealTimeDataCollector
from signals.realtime_signal_generator import SignalProcessor
from app_config import AppConfig

# Import new trading engine components
from web.trading_routes import trading_bp, set_trading_engine
from trading.trading_engine import TradingEngine
from trading.trading_config import TradingConfig

logger = logging.getLogger(__name__)

# Global trading system state
trading_system = {
    'authenticated': False,
    'auth': None,
    'client': None,
    'data_collector': None,
    'signal_processor': None,
    'trading_engine': None,  # NEW: Add trading engine
    'running': False,
    'selected_symbols': [],
    'signals': [],
    'start_time': None,
    'account_info': None,
    'main_thread': None,
    'backfill_complete': False,
    'trading_config': None  # NEW: Trading configuration
}

def require_auth(f):
    """Decorator to require authentication for routes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not trading_system['authenticated']:
            return redirect('/')
        return f(*args, **kwargs)
    return decorated_function

def create_app():
    """Create and configure Flask application"""
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.urandom(24)
    
    # Initialize SocketIO for real-time updates
    socketio = SocketIO(app, cors_allowed_origins="*")
    
    # Store socketio in app config for access from other modules
    app.socketio = socketio
    
    # ==================== PAGE ROUTES ====================
    
    @app.route('/')
    def auth_page():
        """Authentication page"""
        if trading_system['authenticated']:
            return redirect('/symbols')
        return render_template('auth.html')
    
    @app.route('/symbols')
    @require_auth
    def symbols_page():
        """Symbol selection page"""
        return render_template('symbols.html')
    
    @app.route('/dashboard')
    @require_auth
    def dashboard_page():
        """Trading dashboard page"""
        return render_template('dashboard.html')
    
    @app.route('/trading_dashboard')  # Changed from '/trading'
    @require_auth
    def trading_dashboard_page():
        """Trading engine dashboard page"""
        return render_template('trading_dashboard.html')
    
    @app.route('/index')
    def index():
        """Legacy index route - redirect to auth"""
        return redirect('/')
    
    # ==================== API ROUTES ====================
    
# In web/trading_app.py - Replace the /api/status endpoint

    @app.route('/api/status')
    def get_status():
        """Get current system status"""
        status = {
            'authenticated': trading_system['authenticated'],
            'running': trading_system['running'],
            'selected_symbols': trading_system['selected_symbols'],
            'total_signals': len(trading_system['signals']),
            'start_time': trading_system['start_time'].isoformat() if trading_system['start_time'] else None,
            'account_type': trading_system.get('account_info', {}).get('accountType', 'Unknown') if trading_system['authenticated'] else None
        }
        
        # ✅ FIX: Add detailed trading engine status
        if trading_system.get('trading_engine'):
            try:
                engine = trading_system['trading_engine']
                
                # Get engine status
                engine_status = engine.get_status()
                
                # Get slot allocation
                slot_summary = engine.position_manager.get_slot_summary() if hasattr(engine, 'position_manager') else {}
                
                # Get account balance
                current_balance = engine.account_manager.current_balance if hasattr(engine, 'account_manager') else 0
                
                status['trading_engine'] = {
                    'running': engine.running,  # Direct attribute check
                    'positions_count': engine_status.get('positions', 0),
                    'balance': current_balance or 0,
                    'equity': engine_status.get('equity', 0.0),
                    'daily_pnl': engine_status.get('daily_pnl', 0.0),
                    'slot_status': slot_summary,
                    'stats': engine_status.get('stats', {}),
                    'start_time': engine.start_time.isoformat() if hasattr(engine, 'start_time') and engine.start_time else None
                }
                
                logger.debug(f"Trading engine status: running={engine.running}, balance={current_balance}")
                
            except Exception as e:
                logger.error(f"Error getting trading engine status: {e}")
                import traceback
                logger.error(traceback.format_exc())
                
                # Provide fallback status
                status['trading_engine'] = {
                    'running': False,
                    'error': str(e)
                }
        else:
            status['trading_engine'] = None
        
        return jsonify(status)
# In web/trading_app.py, update the authenticate function:

    @app.route('/api/authenticate', methods=['POST'])
    def authenticate():
        """Authenticate with Binance API"""
        try:
            logger.info("Authentication attempt...")
            
            auth = BinanceAuth()
            client = auth.authenticate()
            account_info = auth.get_account_info()
            
            trading_system['authenticated'] = True
            trading_system['auth'] = auth
            trading_system['client'] = client
            trading_system['account_info'] = account_info
            
            # Initialize trading configuration
            trading_system['trading_config'] = TradingConfig()
            
            logger.info("Authentication successful")
            
            return jsonify({
                'success': True,
                'message': 'Authentication successful!',
                'account_type': account_info.get('accountType', 'Unknown'),
                'market_type': 'FUTURES' if AppConfig.USE_FUTURES else 'SPOT'
            })
            
        except Exception as e:
            logger.error(f"Authentication failed: {e}")
            return jsonify({
                'success': False,
                'message': f'Authentication failed: {str(e)}'
            }), 400


    @app.route('/api/symbols/available')
    def get_available_symbols():
        """Get list of available symbols"""
        if not trading_system['authenticated']:
            return jsonify({'error': 'Not authenticated'}), 401
        
        try:
            configured_symbols = AppConfig.SYMBOLS
            
            if AppConfig.USE_FUTURES:
                exchange_info = trading_system['client'].futures_exchange_info()
                available_symbols = {s['symbol'] for s in exchange_info['symbols'] 
                                if s['status'] == 'TRADING' and s['symbol'].endswith('USDT')}
            else:
                exchange_info = trading_system['client'].get_exchange_info()
                available_symbols = {s['symbol'] for s in exchange_info['symbols'] 
                                if s['status'] == 'TRADING' and s['symbol'].endswith('USDT')}
            
            valid_symbols = [s for s in configured_symbols if s in available_symbols]
            
            return jsonify({
                'popular': valid_symbols,
                'all': []
            })
            
        except Exception as e:
            logger.error(f"Error fetching symbols: {e}")
            return jsonify({'error': str(e)}), 500

    @app.route('/api/symbols/select', methods=['POST'])
    def select_symbols():
        """Select symbols for trading"""
        if not trading_system['authenticated']:
            return jsonify({'error': 'Not authenticated'}), 401
        
        data = request.get_json()
        symbols = data.get('symbols', [])
        
        if not symbols:
            return jsonify({'error': 'No symbols selected'}), 400
        
        trading_system['selected_symbols'] = symbols
        logger.info(f"Selected symbols: {symbols}")
        
        return jsonify({
            'success': True,
            'message': f'Selected {len(symbols)} symbols',
            'symbols': symbols
        })
    
    @app.route('/api/trading/start', methods=['POST'])
    def start_trading():
        """Start the trading system with auto-start trading engine"""
        if not trading_system['authenticated']:
            return jsonify({'error': 'Not authenticated'}), 401
        
        if not trading_system['selected_symbols']:
            return jsonify({'error': 'No symbols selected'}), 400
        
        if trading_system['running']:
            return jsonify({'error': 'System already running'}), 400
        
        if trading_system.get('main_thread') and trading_system['main_thread'].is_alive():
            logger.warning("Start command received while previous thread is still shutting down.")
            return jsonify({
                'success': False,
                'error': 'System is still shutting down. Please wait and try again.'
            }), 409

        try:
            logger.info("Starting trading system with auto-trading engine...")
            trading_system['running'] = True
            trading_system['backfill_complete'] = False
            trading_system['start_time'] = datetime.now()       

            def run_trading_system():
                try:
                    # ========================================================
                    # STEP 1: Initialize Components
                    # ========================================================
                    logger.info("🔧 Initializing trading components...")
                    data_collector = RealTimeDataCollector(
                        trading_system['client'],
                        use_futures=AppConfig.USE_FUTURES
                    )
                    signal_processor = SignalProcessor()
                    
                    # Initialize trading engine
                    logger.info("🔧 Initializing trading engine...")
                    trading_engine = TradingEngine(
                        trading_system['client'],
                        signal_processor.signal_generator,
                        trading_system['trading_config']
                    )
                    
                    # Set trading engine for web routes
                    set_trading_engine(trading_engine)
                    
                    trading_system['data_collector'] = data_collector
                    trading_system['signal_processor'] = signal_processor
                    trading_system['trading_engine'] = trading_engine
                    
                    # ========================================================
                    # STEP 2: Setup Signal Handlers
                    # ========================================================
                    signal_processor.signal_handlers.clear()
                    logger.info("✅ Cleared existing signal handlers")
                    
                    # Handler for historical signals (backfill)
                    def historical_signal_handler(signal_data):
                        """Handle historical backfilled signals"""
                        if not trading_system['running']:
                            return
                        
                        trading_system['signals'].append(signal_data)
                        
                        socketio.emit('new_signal', {
                            'timestamp': signal_data['timestamp'].isoformat() if hasattr(signal_data['timestamp'], 'isoformat') else str(signal_data['timestamp']),
                            'symbol': signal_data['symbol'],
                            'signal_type': signal_data['signal_type'],
                            'current_price': signal_data['current_price'],
                            'vwap': signal_data['vwap'],
                            'zero_lag_ema': signal_data['zero_lag_ema'],
                            'percentage_diff': signal_data['percentage_diff'],
                            'is_historical': True
                        })
                        
                        if AppConfig.TELEGRAM_SEND_HISTORICAL_SIGNALS and signal_processor.telegram_notifier:
                            signal_processor.telegram_notifier.send_signal(signal_data)
                            logger.info(f"📜 Historical signal sent to Telegram: {signal_data['symbol']} {signal_data['signal_type']} @ ${signal_data['current_price']:.4f}")
                        else:
                            logger.info(f"📜 Historical: {signal_data['symbol']} {signal_data['signal_type']} @ ${signal_data['current_price']:.4f}")
                    


                    # Handler for REAL-TIME signals
# In trading_app.py, find the realtime_signal_handler function (around line 400-500)
# Replace this section:

                    def realtime_signal_handler(signal_data):
                        """Handle real-time signals - Display AND send to Telegram AND Trading Engine"""
                        if not trading_system['running']:
                            return
                        
                        trading_system['signals'].append(signal_data)
                        
                        # Emit to web dashboard
                        socketio.emit('new_signal', {
                            'timestamp': signal_data['timestamp'].isoformat() if hasattr(signal_data['timestamp'], 'isoformat') else str(signal_data['timestamp']),
                            'symbol': signal_data['symbol'],
                            'signal_type': signal_data['signal_type'],
                            'current_price': signal_data['current_price'],
                            'vwap': signal_data['vwap'],
                            'zero_lag_ema': signal_data['zero_lag_ema'],
                            'percentage_diff': signal_data['percentage_diff'],
                            'is_historical': False
                        })
                        
                        # Send to Telegram
                        if signal_processor.telegram_notifier:
                            signal_processor.telegram_notifier.send_signal(signal_data)
                        
                        logger.info(f"🔴 LIVE SIGNAL: {signal_data['symbol']} {signal_data['signal_type']} @ ${signal_data['current_price']:.4f}")
                        
                        # 🆕 FORWARD SIGNAL TO TRADING ENGINE (FIXED)
                        if trading_system['trading_engine'] and trading_system['trading_engine'].running:
                            try:
                                # ✅ CORRECT METHOD - Use get_symbol_dataframe instead of get_latest_data
                                df = data_collector.get_symbol_dataframe(signal_data['symbol'])
                                
                                if df is not None and not df.empty:
                                    logger.info(f"📊 Forwarding signal to trading engine: {signal_data['symbol']} {signal_data['signal_type']}")
                                    trading_system['trading_engine'].process_signal(
                                        signal_data['symbol'], 
                                        df, 
                                        signal_data
                                    )
                                else:
                                    logger.warning(f"⚠️ No data available for {signal_data['symbol']} - cannot forward to trading engine")
                            except AttributeError as e:
                                logger.error(f"❌ Method error: {e}")
                                logger.error("💡 Hint: Use get_symbol_dataframe() instead of get_latest_data()")
                            except Exception as e:
                                logger.error(f"❌ Error forwarding signal to trading engine: {e}")
                                import traceback
                                logger.error(traceback.format_exc())
                    # Register historical handler during backfill
                    signal_processor.add_signal_handler(historical_signal_handler)
                    
                    # ========================================================
                    # STEP 3: Send Startup Notification
                    # ========================================================
                    if signal_processor.telegram_notifier:
                        signal_processor.telegram_notifier.send_startup_message(
                            trading_system['selected_symbols']
                        )
                        logger.info("📱 System startup notification sent to Telegram")
                    
                    # ========================================================
                    # STEP 4: Backfill Historical Data
                    # ========================================================
                    if AppConfig.TELEGRAM_SEND_HISTORICAL_SIGNALS:
                        logger.info("="*60)
                        logger.info("🔄 BACKFILLING HISTORICAL SIGNALS (WITH TELEGRAM)")
                        logger.info("="*60)
                    else:
                        logger.info("="*60)
                        logger.info("🔄 BACKFILLING HISTORICAL SIGNALS (NO TELEGRAM)")
                        logger.info("="*60)
                    
                    if not trading_system['running']:
                        logger.info("🛑 System stopped before backfill started.")
                        return
                    
                    now = datetime.now()
                    session_start = now.replace(hour=5, minute=30, second=0, microsecond=0)
                    
                    if now < session_start:
                        session_start = session_start - timedelta(days=1)
                    
                    total_historical = 0
                    for symbol in trading_system['selected_symbols']:
                        if not trading_system['running']:
                            logger.info("🛑 Backfilling interrupted by stop command.")
                            return
                        
                        logger.info(f"Backfilling signals for {symbol}")
                        historical_signals = signal_processor.backfill_historical_signals(
                            trading_system['client'],
                            [symbol],
                            session_start
                        )
                        symbol_count = sum(len(signals) for signals in historical_signals.values())
                        total_historical += symbol_count
                        logger.info(f"✅ {symbol}: {symbol_count} historical signals")
                    
                    if not trading_system['running']:
                        logger.info("🛑 System stopped during backfill.")
                        return
                    
                    logger.info(f"✅ Total: {total_historical} historical signals")
                    logger.info("="*60)
                    
                    # ========================================================
                    # STEP 5: Reset Tracking & Switch to Real-Time Handler
                    # ========================================================
                    signal_processor.signal_generator.reset_realtime_tracking()
                    logger.info("✅ Signal tracking reset for real-time monitoring")
                    
                    # Switch to real-time handler
                    signal_processor.signal_handlers = [realtime_signal_handler]
                    trading_system['backfill_complete'] = True
                    
                    # ========================================================
                    # STEP 6: Connect Data Collector Callbacks
                    # ========================================================
                    data_collector.add_signal_callback(signal_processor.process_signal_callback)
                    data_collector.add_price_update_callback(signal_processor.process_price_update_callback)
                    
                    # ========================================================
                    # STEP 7: Start Real-Time Data Collection
                    # ========================================================
                    logger.info("="*60)
                    logger.info("🔍 REAL-TIME MONITORING ACTIVE")
                    logger.info("📱 Telegram notifications ENABLED")
                    logger.info("="*60)
                    
                    data_collector.start_realtime_collection(trading_system['selected_symbols'])
                    
                    # Wait for data to stabilize
                    logger.info("⏳ Waiting for data to stabilize (5 seconds)...")
                    time.sleep(5)
                    
                    # ========================================================
                    # STEP 8: 🆕 AUTO-START TRADING ENGINE (IF ENABLED)
                    # ========================================================
                    if not trading_system['running']:
                        logger.info("🛑 System stopped before engine start.")
                        return
                    
                    # Check if auto-start is enabled
                    if not trading_system['trading_config'].is_auto_trading_enabled():
                        logger.info("="*60)
                        logger.info("✋ AUTO-TRADING DISABLED - Engine NOT started")
                        logger.info("💡 To enable: Set TradingConfig.AUTO_START_ENGINE = True")
                        logger.info("📊 System running in SIGNAL MONITORING mode only")
                        logger.info("="*60)
                        
                        # Continue with main loop (monitoring only)
                        logger.info("✅ Signal monitoring active - manual trading engine start required")
                        
                        while trading_system['running']:
                            try:
                                time.sleep(1)
                            except Exception as e:
                                logger.error(f"Error in main loop: {e}")
                                break
                        
                        logger.info("🛑 Main monitoring loop exited")
                        return
                    
                    try:
                        logger.info("="*60)
                        logger.info("🚀 AUTO-STARTING TRADING ENGINE")
                        logger.info("="*60)
                        
                        # Set symbols for trading engine
                        trading_system['trading_engine'].symbols = trading_system['selected_symbols']
                        
                        # Start the trading engine
                        trading_system['trading_engine'].start()
                        
                        logger.info("✅ Trading engine started successfully!")
                        logger.info(f"💰 Initial balance: ${trading_system['trading_engine'].account_manager.current_balance:.2f}")
                        logger.info(f"📊 Monitoring {len(trading_system['selected_symbols'])} symbols")
                        logger.info(f"🎯 Max positions: {trading_system['trading_config'].MAX_POSITIONS}")
                        logger.info(f"🛡️ Risk per trade: {trading_system['trading_config'].RISK_PER_TRADE*100}%")
                        logger.info("="*60)
                        
                        # Note: No Telegram notification for auto-start (silent start)
                        # Engine start is logged only, not broadcasted
                        
                    except Exception as e:
                        logger.error(f"❌ Failed to start trading engine: {e}")
                        logger.error(f"System will continue with signal monitoring only")
                        import traceback
                        logger.error(traceback.format_exc())
                    
                    # ========================================================
                    # STEP 9: Main Monitoring Loop
                    # ========================================================
                    logger.info("✅ Full trading system active - monitoring for signals...")
                    
                    while trading_system['running']:
                        try:
                            time.sleep(1)
                        except Exception as e:
                            logger.error(f"Error in main loop: {e}")
                            break
                    
                    logger.info("🛑 Main monitoring loop exited")

                except Exception as e:
                    logger.error(f"Error in trading system: {e}")
                    import traceback
                    logger.error(traceback.format_exc())
                finally:
                    if trading_system.get('main_thread') is threading.current_thread():
                        logger.info("Trading thread finished.")
                        trading_system['running'] = False
                        trading_system['backfill_complete'] = False
                        trading_system['main_thread'] = None

            main_thread = threading.Thread(target=run_trading_system)
            main_thread.start()
            trading_system['main_thread'] = main_thread
            
            return jsonify({
                'success': True,
                'message': 'Trading system started - Engine will auto-start after data collection'
            })
            
        except Exception as e:
            logger.error(f"Error starting: {e}")
            trading_system['running'] = False
            return jsonify({'error': str(e)}), 500

    @app.route('/api/trading/stop', methods=['POST'])
    def stop_trading():
        """Stop the trading system"""
        if not trading_system['running']:
            return jsonify({
                'success': True,
                'message': 'System already stopped'
            })
        
        try:
            logger.info("🛑 Stop command received. Signaling trading system to halt...")
            
            # Set running flag FIRST to prevent any new signals
            trading_system['running'] = False
            trading_system['backfill_complete'] = False
            
            # NEW: Stop the trading engine
            if trading_system.get('trading_engine'):
                trading_system['trading_engine'].stop()
                logger.info("✅ Trading engine stopped")
            
            # Stop the signal processor IMMEDIATELY
            if trading_system.get('signal_processor'):
                trading_system['signal_processor'].stop()
                logger.info("✅ SignalProcessor stopped - no more signals will be sent")
                
                # Clear any pending notifications
                if hasattr(trading_system['signal_processor'], 'telegram_notifier'):
                    trading_system['signal_processor'].telegram_notifier = None
                    logger.info("✅ Telegram notifier reference cleared")
            
            # Stop data collection
            if trading_system['data_collector']:
                trading_system['data_collector'].stop_collection()
                logger.info("✅ Data collector stopped")
            
            # Wait for the main thread to finish
            main_thread = trading_system.get('main_thread')
            if main_thread is not None and main_thread.is_alive():
                logger.info("Waiting for main trading thread to stop...")
                main_thread.join(timeout=15)
                
                if main_thread.is_alive():
                    logger.warning("⚠️ Main trading thread did not stop in time.")
                else:
                    logger.info("✅ Main trading thread stopped successfully.")
            
            # Send the system stopped notification (after everything is stopped)
            if AppConfig.TELEGRAM_ENABLED:
                from notifications.telegram_notifier import TelegramNotifier
                notifier = TelegramNotifier()
                notifier.send_system_stopped()
                logger.info("📱 System stopped notification sent to Telegram")
            
            # Clear references
            trading_system['main_thread'] = None
            trading_system['data_collector'] = None
            trading_system['signal_processor'] = None
            trading_system['trading_engine'] = None  # NEW: Clear trading engine reference
            
            logger.info("✅ Trading system fully stopped.")
            
            return jsonify({
                'success': True,
                'message': 'Trading system stopped'
            })
            
        except Exception as e:
            logger.error(f"Error stopping trading system: {e}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/trading/engine/start', methods=['POST'])
    @require_auth
    def start_trading_engine():
        """Start the autonomous trading engine"""
        if not trading_system['trading_engine']:
            return jsonify({'error': 'Trading engine not initialized'}), 400
        
        # Check if engine is already running
        if trading_system['trading_engine'].running:
            return jsonify({'warning': 'Trading engine is already running'}), 200
        
        try:
            trading_system['trading_engine'].start()
            logger.info("✅ Trading engine started")
            return jsonify({'success': True, 'message': 'Trading engine started'})
        except Exception as e:
            logger.error(f"Error starting trading engine: {e}")
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/trading/engine/stop', methods=['POST'])
    @require_auth
    def stop_trading_engine():
        """Stop the autonomous trading engine"""
        if not trading_system['trading_engine']:
            return jsonify({'error': 'Trading engine not initialized'}), 400
        
        try:
            trading_system['trading_engine'].stop()
            logger.info("✅ Trading engine stopped")
            return jsonify({'success': True, 'message': 'Trading engine stopped'})
        except Exception as e:
            logger.error(f"Error stopping trading engine: {e}")
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/trading/engine/emergency_stop', methods=['POST'])
    @require_auth
    def emergency_stop_trading_engine():
        """Emergency stop the trading engine"""
        if not trading_system['trading_engine']:
            return jsonify({'error': 'Trading engine not initialized'}), 400
        
        try:
            trading_system['trading_engine'].emergency_stop()
            logger.info("🚨 Emergency stop completed")
            return jsonify({'success': True, 'message': 'Emergency stop completed'})
        except Exception as e:
            logger.error(f"Error during emergency stop: {e}")
            return jsonify({'error': str(e)}), 500
        
    @app.route('/api/trading/engine/status', methods=['GET'])
    @require_auth
    def get_trading_engine_status():
        """Get detailed trading engine status with slot allocation"""
        if not trading_system['trading_engine']:
            return jsonify({'error': 'Trading engine not initialized'}), 400
        
        try:
            # get_detailed_status() now includes slot_allocation
            status = trading_system['trading_engine'].get_detailed_status()
            return jsonify(status)
        except Exception as e:
            logger.error(f"Error getting trading engine status: {e}")
            return jsonify({'error': str(e)}), 500
        



    @app.route('/api/trading/slots', methods=['GET'])
    @require_auth
    def get_slot_status():
        """Get detailed slot allocation status"""
        if not trading_system['trading_engine']:
            return jsonify({'error': 'Trading engine not initialized'}), 400
        
        try:
            slot_summary = trading_system['trading_engine'].position_manager.get_slot_summary()
            return jsonify(slot_summary)
        except Exception as e:
            logger.error(f"Error getting slot status: {e}")
            return jsonify({'error': str(e)}), 500

    @app.route('/api/trading/stats', methods=['GET'])
    @require_auth
    def get_trading_stats():
        """Get trading statistics including reversals"""
        if not trading_system['trading_engine']:
            return jsonify({'error': 'Trading engine not initialized'}), 400
        
        try:
            stats = trading_system['trading_engine'].stats
            performance = trading_system['trading_engine'].account_manager.get_performance_metrics()
            
            return jsonify({
                'engine_stats': stats,
                'performance_metrics': performance
            })
        except Exception as e:
            logger.error(f"Error getting trading stats: {e}")
            return jsonify({'error': str(e)}), 500



    
    @app.route('/api/signals')
    def get_signals():
        """Get all generated signals"""
        return jsonify({
            'signals': [
                {
                    'timestamp': s['timestamp'].isoformat() if hasattr(s['timestamp'], 'isoformat') else str(s['timestamp']),
                    'symbol': s['symbol'],
                    'signal_type': s['signal_type'],
                    'current_price': s['current_price'],
                    'vwap': s['vwap'],
                    'zero_lag_ema': s['zero_lag_ema'],
                    'percentage_diff': s['percentage_diff']
                }
                for s in trading_system['signals']
            ]
        })
    
    @app.route('/api/signals/clear', methods=['POST'])
    def clear_signals():
        """Clear all signals"""
        trading_system['signals'].clear()
        logger.info("Signals cleared")
        return jsonify({'success': True, 'message': 'Signals cleared'})
    
    # ==================== SOCKETIO EVENTS ====================
    
    @socketio.on('connect')
    def handle_connect():
        logger.info('Client connected')
        emit('connection_response', {'status': 'connected'})
    
    @socketio.on('disconnect')
    def handle_disconnect():
        logger.info('Client disconnected')
    
    @socketio.on('request_status')
    def handle_status_request():
        status_data = {
            'authenticated': trading_system['authenticated'],
            'running': trading_system['running'],
            'selected_symbols': trading_system['selected_symbols'],
            'total_signals': len(trading_system['signals'])
        }
        
        # Add trading engine status with slots
        if trading_system['trading_engine']:
            try:
                engine_status = trading_system['trading_engine'].get_status()
                status_data['trading_engine'] = {
                    'running': engine_status.get('running', False),
                    'positions_count': engine_status.get('positions', 0),
                    'equity': engine_status.get('equity', 0.0),
                    'daily_pnl': engine_status.get('daily_pnl', 0.0),
                    'slot_status': engine_status.get('slot_status', {}),  # 🆕
                    'stats': engine_status.get('stats', {})  # 🆕 Include stats
                }
            except Exception as e:
                logger.error(f"Error in handle_status_request: {e}")
        
        emit('status_update', status_data)
    # Register the trading blueprint
    app.register_blueprint(trading_bp)
    
    return app, socketio  # ← CRITICAL: Must be indented 4 spaces (same as "app = Flask(__name__)")

def init_trading_system():
    """Initialize trading system state"""
    logger.info("Trading system initialized and ready")
    logger.info("Waiting for user authentication via web interface...")
    
    if AppConfig.ENABLE_SESSION_FILTER:
        start_time = f"{AppConfig.SESSION_START_HOUR:02d}:{AppConfig.SESSION_START_MINUTE:02d}"
        end_time = f"{AppConfig.SESSION_END_HOUR:02d}:{AppConfig.SESSION_END_MINUTE:02d}"
        
        blocked_start = end_time
        blocked_end = start_time
        
        logger.info("="*60)
        logger.info("⏰ TRADING SESSION FILTER ACTIVE")
        logger.info(f"✅ Active Hours: {start_time} - {end_time} IST")
        logger.info(f"⏸️  Blocked Hours: {blocked_start} - {blocked_end} IST")
        logger.info(f"🕐 Current Time: {datetime.now().strftime('%H:%M:%S')} IST")
        
        now = datetime.now()
        from signals.realtime_signal_generator import RealTimeSignalGenerator
        temp_gen = RealTimeSignalGenerator()
        if temp_gen.is_within_trading_session(now):
            logger.info("✅ Currently IN trading session - signals will be generated")
        else:
            logger.info("⏸️  Currently OUTSIDE trading session - signals paused until next session")
        logger.info("="*60)