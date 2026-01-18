# # trading/trading_engine.py
# """
# Trading Engine - Main orchestrator for autonomous trading
# Updated to use unified PositionManager and AccountManager
# """
# import logging
# import threading
# import time
# from datetime import datetime
# from typing import Dict, List, Optional

# from app_config import AppConfig
# from trading.managers.trade_executor import TradeExecutor
# from trading.managers.position_manager import PositionManager  # NEW: Unified
# from trading.managers.account_manager import AccountManager    # NEW: Unified
# from trading.managers.risk_manager import RiskManager
# from trading.managers.order_manager import OrderManager
# from trading.trading_config import TradingConfig

# logger = logging.getLogger(__name__)


# class TradingEngine:
#     """
#     Main trading engine - orchestrates all trading operations
#     """
    
#     def __init__(self, client, signal_generator, config):
#         self.client = client
#         self.signal_generator = signal_generator
#         self.config = config
        
#         # ============================================================================
#         # CORE MANAGERS (NEW UNIFIED STRUCTURE)
#         # ============================================================================
        
#         # 1. Position Manager - tracks positions from exchange
#         self.position_manager = PositionManager(
#             client=client,
#             use_futures=config.USE_FUTURES
#         )
        
#         # 2. Account Manager - tracks balance, trades, P&L, performance
#         self.account_manager = AccountManager(
#             client=client,
#             position_manager=self.position_manager,  # Connected!
#             use_futures=config.USE_FUTURES,
#             config=config
#         )
        
#         # 3. Other managers
#         self.order_manager = OrderManager()
#         self.risk_manager = RiskManager(
#             account_manager=self.account_manager,  # Updated to use account_manager
#             config=config
#         )
#         self.executor = TradeExecutor(
#             client=client,
#             order_manager=self.order_manager,
#             position_manager=self.position_manager,
#             config=config
#         )
        
#         # ============================================================================
#         # ENGINE STATE
#         # ============================================================================
        
#         self.running = False
#         self.start_time = None
#         self.symbols = []
        
#         # Emergency stop state
#         self.emergency_stop_active = False
#         self.last_emergency_stop_time = None
        
#         # Statistics
#         self.stats = {
#             'signals_processed': 0,
#             'trades_executed': 0,
#             'errors': 0
#         }
        
#         # Monitoring thread
#         self.monitor_thread = None
#         self.shutdown_event = None
        
#         logger.info("Trading engine initialized with unified managers")
    
#     # ============================================================================
#     # START/STOP ENGINE
#     # ============================================================================
    
#     def start(self):
#         """Start the trading engine"""
#         if self.running:
#             logger.warning("Trading engine is already running")
#             return
        
#         try:
#             logger.info("Starting trading engine...")
            
#             # 1. Initialize positions from exchange
#             if not self.position_manager.initialize():
#                 raise Exception("Failed to initialize positions")
            
#             # 2. Initialize balance from exchange
#             if not self.account_manager.initialize_balance():
#                 raise Exception("Failed to initialize balance")
            
#             # 3. Start auto-updates
#             self.position_manager.start_auto_updates(interval=5)
#             self.account_manager.start_auto_updates(interval=60)
            
#             # 4. Start position monitoring
#             self._start_position_monitoring()
            
#             # 5. Set engine state
#             self.running = True
#             self.start_time = datetime.now()
#             self.emergency_stop_active = False
            
#             logger.info("✅ Trading engine started successfully")
#             logger.info(f"Initial balance: ${self.account_manager.current_balance:.2f}")
#             logger.info(f"Open positions: {self.position_manager.get_position_count()}")
            
#         except Exception as e:
#             logger.error(f"❌ Error starting trading engine: {e}")
#             self.running = False
#             raise
    
#     def stop(self):
#         """Stop the trading engine"""
#         if not self.running:
#             logger.warning("Trading engine is not running")
#             return
        
#         try:
#             logger.info("Stopping trading engine...")
            
#             # 1. Stop position monitoring
#             self._stop_position_monitoring()
            
#             # 2. Stop auto-updates
#             self.position_manager.stop_auto_updates()
#             self.account_manager.stop_auto_updates()
            
#             # 3. Set engine state
#             self.running = False
#             self.start_time = None
            
#             logger.info("✅ Trading engine stopped")
            
#         except Exception as e:
#             logger.error(f"Error stopping trading engine: {e}")
#             raise
    
#     def emergency_stop(self):
#         """Emergency stop - close all positions immediately"""
#         logger.warning("🚨 EMERGENCY STOP INITIATED")
        
#         # Set emergency state
#         self.emergency_stop_active = True
#         self.last_emergency_stop_time = datetime.now()
        
#         # Close all positions
#         positions = self.position_manager.get_all_positions()
#         positions_closed = 0
        
#         for symbol, position in positions.items():
#             try:
#                 current_price = self.executor.get_current_price(symbol)
#                 if current_price:
#                     self._close_position(symbol, current_price, datetime.now(), "Emergency stop")
#                     positions_closed += 1
#             except Exception as e:
#                 logger.error(f"Error closing {symbol} during emergency: {e}")
        
#         # Stop the engine
#         self.stop()
        
#         if positions_closed > 0:
#             logger.error(f"Emergency stop completed - {positions_closed} positions closed")
#         else:
#             logger.info("Emergency stop completed - no positions to close")
    
#     # ============================================================================
#     # SIGNAL PROCESSING
#     # ============================================================================
    
#     def process_signal(self, symbol: str, df, signal_data: Dict):
#         """Process a trading signal and execute trades"""
#         try:
#             # Only process signals for configured symbols
#             if symbol not in self.symbols:
#                 logger.debug(f"Ignoring signal for {symbol} - not in trading list")
#                 return
            
#             self.stats['signals_processed'] += 1
#             logger.info(f"Processing signal for {symbol}: {signal_data['signal_type']}")
            
#             # Extract signal information
#             signal_type = signal_data['signal_type']
#             current_price = signal_data['current_price']
#             timestamp = signal_data['timestamp']
            
#             # Get current position
#             position = self.position_manager.get_position(symbol)
#             has_position = position is not None
            
#             # Handle BUY signal
#             if signal_type == 'UPSIDE':
#                 if not has_position:
#                     self._handle_buy_signal(symbol, current_price, timestamp)
#                 elif position['side'] == 'SELL':
#                     # Close short and open long
#                     self._close_position(symbol, current_price, timestamp, "Signal reversal")
#                     self._handle_buy_signal(symbol, current_price, timestamp)
            
#             # Handle SELL signal
#             elif signal_type == 'DOWNSIDE':
#                 if not has_position:
#                     self._handle_sell_signal(symbol, current_price, timestamp)
#                 elif position['side'] == 'BUY':
#                     # Close long position
#                     self._close_position(symbol, current_price, timestamp, "Signal reversal")
            
#         except Exception as e:
#             self.stats['errors'] += 1
#             logger.error(f"Error processing signal for {symbol}: {e}")
#             if self.config.EMERGENCY_STOP_ON_ERROR:
#                 self.emergency_stop()
    
#     def _handle_buy_signal(self, symbol: str, price: float, timestamp: datetime):
#         """Handle a BUY signal - open long position"""
#         # Check if we can open a new position
#         if not self.risk_manager.can_open_position(symbol):
#             logger.info(f"Cannot open BUY position for {symbol} - risk limits reached")
#             return
        
#         # Calculate position size and stop levels
#         stop_loss_price = price * (1 - self.config.STOP_LOSS_PERCENTAGE)
#         take_profit_price = price * (1 + self.config.TAKE_PROFIT_PERCENTAGE)
        
#         position_size = self.risk_manager.calculate_position_size(
#             symbol, price, stop_loss_price
#         )
        
#         if position_size <= 0:
#             logger.warning(f"Invalid position size for {symbol}")
#             return
        
#         # Place the order
#         if self.config.USE_MARKET_ORDERS:
#             order_result = self.executor.place_market_order(symbol, 'BUY', position_size)
#         else:
#             limit_price = price * (1 + self.config.LIMIT_ORDER_SLIPPAGE)
#             order_result = self.executor.place_limit_order(symbol, 'BUY', position_size, limit_price)
        
#         if order_result['success']:
#             executed_price = order_result.get('executed_price', price)
            
#             # Track the order
#             self.order_manager.add_order({
#                 'order_id': order_result['order_id'],
#                 'symbol': symbol,
#                 'side': 'BUY',
#                 'type': 'MARKET' if self.config.USE_MARKET_ORDERS else 'LIMIT',
#                 'quantity': position_size,
#                 'price': executed_price,
#                 'status': 'FILLED'
#             })
            
#             # Open position
#             self.position_manager.open_position(symbol, 'BUY', position_size, executed_price)
            
#             # Set stop levels
#             self.position_manager.update_stop_levels(
#                 symbol,
#                 stop_loss=stop_loss_price,
#                 take_profit=take_profit_price,
#                 trailing_stop=stop_loss_price if self.config.TRAILING_STOP_ENABLED else None
#             )
            
#             self.stats['trades_executed'] += 1
#             logger.info(f"✅ Opened BUY position: {symbol} {position_size} @ {executed_price}")
#         else:
#             logger.error(f"❌ Failed to place BUY order for {symbol}: {order_result.get('error')}")
    
#     def _handle_sell_signal(self, symbol: str, price: float, timestamp: datetime):
#         """Handle a SELL signal - open short position (futures only)"""
#         # Check if we can open a new position
#         if not self.risk_manager.can_open_position(symbol):
#             logger.info(f"Cannot open SELL position for {symbol} - risk limits reached")
#             return
        
#         # Calculate position size and stop levels
#         stop_loss_price = price * (1 + self.config.STOP_LOSS_PERCENTAGE)
#         take_profit_price = price * (1 - self.config.TAKE_PROFIT_PERCENTAGE)
        
#         position_size = self.risk_manager.calculate_position_size(
#             symbol, price, stop_loss_price
#         )
        
#         if position_size <= 0:
#             logger.warning(f"Invalid position size for {symbol}")
#             return
        
#         # Place the order
#         if self.config.USE_MARKET_ORDERS:
#             order_result = self.executor.place_market_order(symbol, 'SELL', position_size)
#         else:
#             limit_price = price * (1 - self.config.LIMIT_ORDER_SLIPPAGE)
#             order_result = self.executor.place_limit_order(symbol, 'SELL', position_size, limit_price)
        
#         if order_result['success']:
#             executed_price = order_result.get('executed_price', price)
            
#             # Track the order
#             self.order_manager.add_order({
#                 'order_id': order_result['order_id'],
#                 'symbol': symbol,
#                 'side': 'SELL',
#                 'type': 'MARKET' if self.config.USE_MARKET_ORDERS else 'LIMIT',
#                 'quantity': position_size,
#                 'price': executed_price,
#                 'status': 'FILLED'
#             })
            
#             # Open position
#             self.position_manager.open_position(symbol, 'SELL', position_size, executed_price)
            
#             # Set stop levels
#             self.position_manager.update_stop_levels(
#                 symbol,
#                 stop_loss=stop_loss_price,
#                 take_profit=take_profit_price,
#                 trailing_stop=stop_loss_price if self.config.TRAILING_STOP_ENABLED else None
#             )
            
#             self.stats['trades_executed'] += 1
#             logger.info(f"✅ Opened SELL position: {symbol} {position_size} @ {executed_price}")
#         else:
#             logger.error(f"❌ Failed to place SELL order for {symbol}: {order_result.get('error')}")
    
#     def _close_position(self, symbol: str, price: float, timestamp: datetime, reason: str):
#         """Close an existing position"""
#         position = self.position_manager.get_position(symbol)
#         if not position:
#             logger.warning(f"No open position found for {symbol}")
#             return
        
#         # Place closing order
#         close_side = 'SELL' if position['side'] == 'BUY' else 'BUY'
        
#         # Always use market orders for closing
#         order_result = self.executor.place_market_order(symbol, close_side, position['quantity'])
        
#         if order_result['success']:
#             executed_price = order_result.get('executed_price', price)
            
#             # Track the order
#             self.order_manager.add_order({
#                 'order_id': order_result['order_id'],
#                 'symbol': symbol,
#                 'side': close_side,
#                 'type': 'MARKET',
#                 'quantity': position['quantity'],
#                 'price': executed_price,
#                 'status': 'FILLED'
#             })
            
#             # Close position and get realized P&L
#             realized_pnl = self.position_manager.close_position(symbol, executed_price, reason)
            
#             # Record the trade
#             trade_data = {
#                 'symbol': symbol,
#                 'side': position['side'],
#                 'quantity': position['quantity'],
#                 'entry_price': position['entry_price'],
#                 'exit_price': executed_price,
#                 'pnl': realized_pnl,
#                 'reason': reason,
#                 'duration': (timestamp - position['open_time']).total_seconds() if position.get('open_time') else 0
#             }
            
#             self.account_manager.record_trade(trade_data)
            
#             # Update risk manager
#             self.risk_manager.update_daily_pnl(realized_pnl)
            
#             logger.info(f"✅ Closed {position['side']} position: {symbol} @ {executed_price} | "
#                        f"P&L: {realized_pnl:.2f} | Reason: {reason}")
#         else:
#             logger.error(f"❌ Failed to close position for {symbol}: {order_result.get('error')}")
    
#     # ============================================================================
#     # POSITION MONITORING
#     # ============================================================================
    
#     def _start_position_monitoring(self):
#         """Start monitoring thread for open positions"""
#         if self.monitor_thread and self.monitor_thread.is_alive():
#             logger.warning("Position monitoring already running")
#             return
        
#         self.shutdown_event = threading.Event()
        
#         def monitor_loop():
#             logger.info("Position monitoring started")
            
#             while self.running and not self.shutdown_event.is_set():
#                 try:
#                     self._monitor_positions()
#                     time.sleep(5)  # Check every 5 seconds
#                 except Exception as e:
#                     logger.error(f"Error in position monitoring: {e}")
#                     time.sleep(10)
            
#             logger.info("Position monitoring stopped")
        
#         self.monitor_thread = threading.Thread(target=monitor_loop, daemon=True)
#         self.monitor_thread.start()
    
#     def _stop_position_monitoring(self):
#         """Stop monitoring thread"""
#         if self.shutdown_event:
#             self.shutdown_event.set()
        
#         if self.monitor_thread and self.monitor_thread.is_alive():
#             self.monitor_thread.join(timeout=5)
    
#     def _monitor_positions(self):
#         """Check all open positions for exit conditions"""
#         positions = self.position_manager.get_all_positions()
        
#         for symbol, position in positions.items():
#             try:
#                 # Get current price
#                 current_price = self.executor.get_current_price(symbol)
#                 if current_price is None:
#                     continue
                
#                 # Update position P&L
#                 self.position_manager.update_position_pnl(symbol, current_price)
                
#                 # Check exit conditions
#                 exit_reason = None
                
#                 # Check stop loss
#                 if self.risk_manager.check_stop_loss(symbol, current_price, position):
#                     exit_reason = "Stop loss"
                
#                 # Check take profit
#                 elif self.risk_manager.check_take_profit(symbol, current_price, position):
#                     exit_reason = "Take profit"
                
#                 # Check trailing stop
#                 elif self.config.TRAILING_STOP_ENABLED and self.risk_manager.check_trailing_stop(symbol, current_price, position):
#                     exit_reason = "Trailing stop"
                
#                 # Close position if exit condition met
#                 if exit_reason:
#                     self._close_position(symbol, current_price, datetime.now(), exit_reason)
            
#             except Exception as e:
#                 logger.error(f"Error monitoring {symbol}: {e}")
    
#     # ============================================================================
#     # STATUS & REPORTING
#     # ============================================================================
    
#     def get_status(self):
#         """Get basic engine status"""
#         return {
#             'running': self.running,
#             'start_time': self.start_time.isoformat() if self.start_time else None,
#             'positions': self.position_manager.get_position_count(),
#             'balance': self.account_manager.current_balance or 0,
#             'equity': (self.account_manager.total_balance or 0) + self.position_manager.get_total_unrealized_pnl(),
#             'daily_pnl': self._get_daily_pnl(),
#             'stats': self.stats,
#             'symbols': self.symbols
#         }
    
#     def get_detailed_status(self):
#         """Get comprehensive engine status"""
#         # Get account summary
#         account_summary = self.account_manager.get_account_summary()
        
#         # Get position summary
#         position_summary = self.position_manager.get_position_summary()
        
#         # Get risk metrics
#         risk_metrics = self.risk_manager.get_risk_metrics()
        
#         # Calculate today's stats
#         today_trades = self._get_today_trades()
#         daily_pnl = sum(t.get('pnl', 0) for t in today_trades)
        
#         return {
#             # Engine state
#             'running': self.running,
#             'start_time': self.start_time.isoformat() if self.start_time else None,
#             'symbols': self.symbols,
#             'stats': self.stats,
            
#             # Emergency state
#             'engine_status': {
#                 'engine_running': self.running,
#                 'emergency_stop': self.emergency_stop_active,
#                 'last_emergency_stop': self.last_emergency_stop_time.isoformat() if self.last_emergency_stop_time else None,
#                 'account_balance': self.account_manager.current_balance or 0,
#                 'available_balance': self.account_manager.available_balance or 0,
#                 'daily_trade_count': len(today_trades),
#                 'has_active_position': self.position_manager.get_position_count() > 0
#             },
            
#             # Account info
#             'account': account_summary,
#             'portfolio': account_summary['balance'],
            
#             # Positions
#             'positions': list(self.position_manager.get_all_positions().values()),
#             'position_summary': position_summary,
#             'position_history': self.position_manager.get_closed_positions(limit=20),
            
#             # Orders
#             'orders': self.order_manager.get_open_orders(),
            
#             # Performance
#             'performance': account_summary['performance'],
#             'equity_curve': self.account_manager.get_equity_curve(days=30),
#             'daily_performance': self.account_manager.get_daily_performance(days=30),
            
#             # Trades
#             'trade_history': self.account_manager.get_trade_history(limit=20),
#             'pnl_history': today_trades,
            
#             # Risk
#             'risk_metrics': risk_metrics,
#             'risk_summary': {
#                 'risk_level': 'HIGH' if self.emergency_stop_active else risk_metrics.get('risk_level', 'LOW'),
#                 'system_health': 50 if self.emergency_stop_active else 100,
#                 'account_health_score': risk_metrics.get('account_health_score', 100),
#                 'daily_pnl': daily_pnl,
#                 'circuit_breaker_active': self.emergency_stop_active,
#                 'loss_tracking': risk_metrics.get('loss_tracking', {})
#             }
#         }
    
#     def _get_daily_pnl(self):
#         """Get today's realized P&L"""
#         today_trades = self._get_today_trades()
#         return sum(t.get('pnl', 0) for t in today_trades)
    
#     def _get_today_trades(self):
#         """Get trades from today"""
#         all_trades = self.account_manager.get_trade_history(limit=1000)
#         today = datetime.now().date()
        
#         today_trades = []
#         for trade in all_trades:
#             try:
#                 ts = trade.get('timestamp')
#                 if isinstance(ts, str):
#                     trade_date = datetime.fromisoformat(ts.replace('Z', '+00:00')).date()
#                 elif isinstance(ts, (int, float)):
#                     trade_date = datetime.fromtimestamp(ts).date()
#                 elif isinstance(ts, datetime):
#                     trade_date = ts.date()
#                 else:
#                     continue
                
#                 if trade_date == today:
#                     today_trades.append(trade)
#             except:
#                 continue
        
#         return today_trades
    
#     # ============================================================================
#     # CLEANUP
#     # ============================================================================
    
#     def cleanup(self):
#         """Cleanup all resources"""
#         logger.info("Cleaning up trading engine...")
        
#         if self.running:
#             self.stop()
        
#         self.position_manager.cleanup()
#         self.account_manager.cleanup()
        
#         logger.info("Trading engine cleanup complete")


# trading/trading_engine.py
"""
Trading Engine - 3-Slot Signal Reversal System
"""
import logging
import threading
import time
from datetime import datetime
from typing import Dict, List, Optional

from app_config import AppConfig
from trading.managers.trade_executor import TradeExecutor
from trading.managers.position_manager import PositionManager
from trading.managers.account_manager import AccountManager
from trading.managers.risk_manager import RiskManager
from trading.managers.order_manager import OrderManager
from trading.trading_config import TradingConfig

logger = logging.getLogger(__name__)


class TradingEngine:
    """
    3-Slot Trading Engine with Signal Reversal Strategy
    """
    
    def __init__(self, client, signal_generator, config):
        self.client = client
        self.signal_generator = signal_generator
        self.config = config
        
        # Core managers
        self.position_manager = PositionManager(
            client=client,
            use_futures=config.USE_FUTURES
        )
        
        self.account_manager = AccountManager(
            client=client,
            position_manager=self.position_manager,
            use_futures=config.USE_FUTURES,
            config=config
        )
        
        self.order_manager = OrderManager()
        
        self.risk_manager = RiskManager(
            account_manager=self.account_manager,
            config=config
        )
        
        self.executor = TradeExecutor(
            client=client,
            order_manager=self.order_manager,
            position_manager=self.position_manager,
            config=config
        )
        
        # Engine state
        self.running = False
        self.start_time = None
        self.symbols = []
        
        # Emergency stop
        self.emergency_stop_active = False
        self.last_emergency_stop_time = None
        
        # Statistics
        self.stats = {
            'signals_processed': 0,
            'trades_executed': 0,
            'reversals_executed': 0,
            'errors': 0,
            'signals_ignored_no_slots': 0
        }
        
        # Monitoring thread
        self.monitor_thread = None
        self.shutdown_event = None
        
        logger.info("🚀 3-Slot Signal Reversal Trading Engine initialized")
    
    # ============================================================================
    # START/STOP ENGINE
    # ============================================================================
    
    def start(self):
        """Start the trading engine"""
        if self.running:
            logger.warning("Trading engine already running")
            return
        
        try:
            logger.info("="*80)
            logger.info("STARTING 3-SLOT SIGNAL REVERSAL TRADING ENGINE")
            logger.info("="*80)
            
            # Initialize
            if not self.position_manager.initialize():
                raise Exception("Failed to initialize positions")
            
            if not self.account_manager.initialize_balance():
                raise Exception("Failed to initialize balance")
            
            # Start auto-updates
            self.position_manager.start_auto_updates(interval=5)
            self.account_manager.start_auto_updates(interval=60)
            
            # Start monitoring
            self._start_position_monitoring()
            
            # Set engine state
            self.running = True
            self.start_time = datetime.now()
            self.emergency_stop_active = False
            
            # Print status
            logger.info(f"✅ Trading engine started")
            logger.info(f"📊 Balance: ${self.account_manager.current_balance:.2f}")
            logger.info(f"📈 Open positions: {self.position_manager.get_position_count()}")
            logger.info(f"🎰 Slot status: {self.position_manager.get_slot_summary()}")
            logger.info(f"⚙️  Config: {self.config.POSITION_SIZE_LOTS} lots @ {self.config.LEVERAGE}x leverage")
            logger.info(f"🎯 SL: {self.config.STOP_LOSS_PERCENTAGE}% | TP: {self.config.TAKE_PROFIT_PERCENTAGE}%")
            logger.info("="*80)
            
        except Exception as e:
            logger.error(f"❌ Error starting engine: {e}")
            self.running = False
            raise
    
    def stop(self):
        """Stop the trading engine"""
        if not self.running:
            return
        
        try:
            logger.info("Stopping trading engine...")
            
            self._stop_position_monitoring()
            self.position_manager.stop_auto_updates()
            self.account_manager.stop_auto_updates()
            
            self.running = False
            self.start_time = None
            
            logger.info("✅ Trading engine stopped")
            
        except Exception as e:
            logger.error(f"Error stopping engine: {e}")
            raise
    
    def emergency_stop(self):
        """Emergency stop - close all positions"""
        logger.warning("🚨 EMERGENCY STOP INITIATED")
        
        self.emergency_stop_active = True
        self.last_emergency_stop_time = datetime.now()
        
        positions = self.position_manager.get_all_positions()
        for symbol, position in positions.items():
            try:
                current_price = self.executor.get_current_price(symbol)
                if current_price:
                    self._close_position(symbol, current_price, datetime.now(), "Emergency stop")
            except Exception as e:
                logger.error(f"Error closing {symbol}: {e}")
        
        self.stop()
    
    # ============================================================================
    # SIGNAL PROCESSING (3-SLOT + REVERSAL LOGIC)
    # ============================================================================
    
    def process_signal(self, symbol: str, df, signal_data: Dict):
        """
        Process signal with 3-slot management and reversal strategy
        """
        try:
            if symbol not in self.symbols:
                logger.debug(f"Ignoring signal for {symbol} - not in trading list")
                return
            
            self.stats['signals_processed'] += 1
            
            signal_type = signal_data['signal_type']
            current_price = signal_data['current_price']
            timestamp = signal_data['timestamp']
            
            logger.info("="*80)
            logger.info(f"📡 NEW SIGNAL: {symbol} {signal_type} @ ${current_price:.4f}")
            
            # Get current position for this symbol
            position = self.position_manager.get_position(symbol)
            
            if position:
                # CASE 1: Symbol already has a position
                logger.info(f"📌 Current position: {position['side']} @ ${position['entry_price']:.4f}")
                
                if self._is_opposite_signal(position, signal_type):
                    # Signal reversal
                    logger.info(f"🔄 SIGNAL REVERSAL DETECTED")
                    self._execute_signal_reversal(symbol, position, signal_type, current_price, timestamp)
                else:
                    # Same direction - ignore
                    logger.info(f"⏭️  Ignoring {signal_type} signal - already have {position['side']} position")
            else:
                # CASE 2: No position for this symbol
                if self.position_manager.can_open_new_position(symbol):
                    # Open new position
                    logger.info(f"🆕 Opening new position")
                    if signal_type == 'UPSIDE':
                        self._handle_buy_signal(symbol, current_price, timestamp)
                    else:
                        self._handle_sell_signal(symbol, current_price, timestamp)
                else:
                    # All slots full
                    self.stats['signals_ignored_no_slots'] += 1
                    logger.warning(f"🚫 All 3 slots occupied - cannot open position for {symbol}")
                    logger.info(f"🎰 Current slots: {self.position_manager.get_slot_summary()}")
            
            logger.info("="*80)
            
        except Exception as e:
            self.stats['errors'] += 1
            logger.error(f"❌ Error processing signal: {e}")
            import traceback
            logger.error(traceback.format_exc())
            
            if self.config.EMERGENCY_STOP_ON_ERROR:
                self.emergency_stop()
    
    def _is_opposite_signal(self, position: Dict, signal_type: str) -> bool:
        """Check if signal is opposite to current position"""
        if position['side'] == 'BUY' and signal_type == 'DOWNSIDE':
            return True
        if position['side'] == 'SELL' and signal_type == 'UPSIDE':
            return True
        return False
    
    def _execute_signal_reversal(self, symbol: str, old_position: Dict, 
                                 new_signal_type: str, price: float, timestamp: datetime):
        """
        Execute signal reversal: Close old + Open new position
        """
        try:
            logger.info(f"🔄 Executing signal reversal for {symbol}")
            logger.info(f"   Closing: {old_position['side']} @ ${old_position['entry_price']:.4f}")
            logger.info(f"   Opening: {new_signal_type} @ ${price:.4f}")
            
            # Step 1: Close existing position
            close_result = self._close_position(symbol, price, timestamp, "Signal reversal")
            
            if close_result is False:
                logger.error("Failed to close position during reversal")
                return
            
            # Step 2: Open new position in opposite direction
            if new_signal_type == 'UPSIDE':
                self._handle_buy_signal(symbol, price, timestamp)
            else:
                self._handle_sell_signal(symbol, price, timestamp)
            
            self.stats['reversals_executed'] += 1
            logger.info(f"✅ Signal reversal completed for {symbol}")
            
        except Exception as e:
            logger.error(f"❌ Error during signal reversal: {e}")
    
    # ============================================================================
    # POSITION OPENING (FIXED LOT SIZE)
    # ============================================================================
    
    def _handle_buy_signal(self, symbol: str, price: float, timestamp: datetime):
        """Open LONG position with fixed lot size"""
        try:
            # Check risk limits
            if not self.risk_manager.can_open_position(symbol):
                logger.warning(f"Risk manager blocked BUY signal for {symbol}")
                return
            
            # Calculate stop levels (percentage-based)
            stop_loss_price = price * (1 - self.config.STOP_LOSS_PERCENTAGE / 100)
            take_profit_price = price * (1 + self.config.TAKE_PROFIT_PERCENTAGE / 100)
            
            # Use fixed lot size
            position_size = self.config.POSITION_SIZE_LOTS
            
            logger.info(f"📊 Opening LONG position:")
            logger.info(f"   Symbol: {symbol}")
            logger.info(f"   Size: {position_size} lots")
            logger.info(f"   Entry: ${price:.4f}")
            logger.info(f"   SL: ${stop_loss_price:.4f} (-{self.config.STOP_LOSS_PERCENTAGE}%)")
            logger.info(f"   TP: ${take_profit_price:.4f} (+{self.config.TAKE_PROFIT_PERCENTAGE}%)")
            
            # Place market order
            order_result = self.executor.place_market_order(symbol, 'BUY', position_size)
            
            if order_result['success']:
                executed_price = order_result['executed_price']
                
                # Track order
                self.order_manager.add_order({
                    'order_id': order_result['order_id'],
                    'symbol': symbol,
                    'side': 'BUY',
                    'type': 'MARKET',
                    'quantity': position_size,
                    'price': executed_price,
                    'status': 'FILLED'
                })
                
                # Open position in position manager
                self.position_manager.open_position(symbol, 'BUY', position_size, executed_price)
                
                # Set stop levels
                self.position_manager.update_stop_levels(
                    symbol,
                    stop_loss=stop_loss_price,
                    take_profit=take_profit_price
                )
                
                self.stats['trades_executed'] += 1
                logger.info(f"✅ LONG position opened: {symbol} {position_size} lots @ ${executed_price:.4f}")
                logger.info(f"🎰 Slot status: {self.position_manager.get_slot_summary()}")
            else:
                logger.error(f"❌ Failed to open LONG position: {order_result.get('error')}")
                
        except Exception as e:
            logger.error(f"❌ Error opening LONG position: {e}")
    
    def _handle_sell_signal(self, symbol: str, price: float, timestamp: datetime):
        """Open SHORT position with fixed lot size"""
        try:
            # Check risk limits
            if not self.risk_manager.can_open_position(symbol):
                logger.warning(f"Risk manager blocked SELL signal for {symbol}")
                return
            
            # Calculate stop levels (percentage-based)
            stop_loss_price = price * (1 + self.config.STOP_LOSS_PERCENTAGE / 100)
            take_profit_price = price * (1 - self.config.TAKE_PROFIT_PERCENTAGE / 100)
            
            # Use fixed lot size
            position_size = self.config.POSITION_SIZE_LOTS
            
            logger.info(f"📊 Opening SHORT position:")
            logger.info(f"   Symbol: {symbol}")
            logger.info(f"   Size: {position_size} lots")
            logger.info(f"   Entry: ${price:.4f}")
            logger.info(f"   SL: ${stop_loss_price:.4f} (+{self.config.STOP_LOSS_PERCENTAGE}%)")
            logger.info(f"   TP: ${take_profit_price:.4f} (-{self.config.TAKE_PROFIT_PERCENTAGE}%)")
            
            # Place market order
            order_result = self.executor.place_market_order(symbol, 'SELL', position_size)
            
            if order_result['success']:
                executed_price = order_result['executed_price']
                
                # Track order
                self.order_manager.add_order({
                    'order_id': order_result['order_id'],
                    'symbol': symbol,
                    'side': 'SELL',
                    'type': 'MARKET',
                    'quantity': position_size,
                    'price': executed_price,
                    'status': 'FILLED'
                })
                
                # Open position
                self.position_manager.open_position(symbol, 'SELL', position_size, executed_price)
                
                # Set stop levels
                self.position_manager.update_stop_levels(
                    symbol,
                    stop_loss=stop_loss_price,
                    take_profit=take_profit_price
                )
                
                self.stats['trades_executed'] += 1
                logger.info(f"✅ SHORT position opened: {symbol} {position_size} lots @ ${executed_price:.4f}")
                logger.info(f"🎰 Slot status: {self.position_manager.get_slot_summary()}")
            else:
                logger.error(f"❌ Failed to open SHORT position: {order_result.get('error')}")
                
        except Exception as e:
            logger.error(f"❌ Error opening SHORT position: {e}")
    
    # ============================================================================
    # POSITION CLOSING
    # ============================================================================
    
    def _close_position(self, symbol: str, price: float, timestamp: datetime, reason: str):
        """Close existing position"""
        try:
            position = self.position_manager.get_position(symbol)
            if not position:
                logger.warning(f"No position to close for {symbol}")
                return False
            
            # Determine closing side
            close_side = 'SELL' if position['side'] == 'BUY' else 'BUY'
            
            logger.info(f"🔒 Closing {position['side']} position: {symbol} @ ${price:.4f}")
            logger.info(f"   Reason: {reason}")
            
            # Place closing order
            order_result = self.executor.place_market_order(symbol, close_side, position['quantity'])
            
            if order_result['success']:
                executed_price = order_result['executed_price']
                
                # Track order
                self.order_manager.add_order({
                    'order_id': order_result['order_id'],
                    'symbol': symbol,
                    'side': close_side,
                    'type': 'MARKET',
                    'quantity': position['quantity'],
                    'price': executed_price,
                    'status': 'FILLED'
                })
                
                # Close position and get P&L
                realized_pnl = self.position_manager.close_position(symbol, executed_price, reason)
                
                # Record trade
                trade_data = {
                    'symbol': symbol,
                    'side': position['side'],
                    'quantity': position['quantity'],
                    'entry_price': position['entry_price'],
                    'exit_price': executed_price,
                    'pnl': realized_pnl,
                    'reason': reason,
                    'duration': (timestamp - position['open_time']).total_seconds() if position.get('open_time') else 0
                }
                
                self.account_manager.record_trade(trade_data)
                self.risk_manager.update_daily_pnl(realized_pnl)
                
                pnl_emoji = "💰" if realized_pnl > 0 else "📉"
                logger.info(f"✅ {pnl_emoji} Position closed: {symbol} @ ${executed_price:.4f} | P&L: ${realized_pnl:.2f}")
                logger.info(f"🎰 Slot status: {self.position_manager.get_slot_summary()}")
                
                return True
            else:
                logger.error(f"❌ Failed to close position: {order_result.get('error')}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error closing position: {e}")
            return False
    
    # ============================================================================
    # POSITION MONITORING
    # ============================================================================
    
    def _start_position_monitoring(self):
        """Start position monitoring thread"""
        if self.monitor_thread and self.monitor_thread.is_alive():
            return
        
        self.shutdown_event = threading.Event()
        
        def monitor_loop():
            logger.info("Position monitoring started")
            
            while self.running and not self.shutdown_event.is_set():
                try:
                    self._monitor_positions()
                    time.sleep(self.config.CHECK_POSITIONS_INTERVAL)
                except Exception as e:
                    logger.error(f"Error in monitoring: {e}")
                    time.sleep(10)
        
        self.monitor_thread = threading.Thread(target=monitor_loop, daemon=True)
        self.monitor_thread.start()
    
    def _stop_position_monitoring(self):
        """Stop monitoring thread"""
        if self.shutdown_event:
            self.shutdown_event.set()
        
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=5)
    
    def _monitor_positions(self):
        """Monitor positions for SL/TP"""
        positions = self.position_manager.get_all_positions()
        
        for symbol, position in positions.items():
            try:
                current_price = self.executor.get_current_price(symbol)
                if not current_price:
                    continue
                
                # Update P&L
                self.position_manager.update_position_pnl(symbol, current_price)
                
                # Check stop loss
                if self.risk_manager.check_stop_loss(symbol, current_price, position):
                    self._close_position(symbol, current_price, datetime.now(), "Stop loss")
                
                # Check take profit
                elif self.risk_manager.check_take_profit(symbol, current_price, position):
                    self._close_position(symbol, current_price, datetime.now(), "Take profit")
                
            except Exception as e:
                logger.error(f"Error monitoring {symbol}: {e}")
    
    # ============================================================================
    # STATUS & REPORTING
    # ============================================================================
    
    def get_status(self):
        """Get basic engine status"""
        return {
            'running': self.running,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'positions': self.position_manager.get_position_count(),
            'balance': self.account_manager.current_balance or 0,
            'equity': (self.account_manager.total_balance or 0) + self.position_manager.get_total_unrealized_pnl(),
            'daily_pnl': self._get_daily_pnl(),
            'stats': self.stats,
            'symbols': self.symbols,
            'slot_status': self.position_manager.get_slot_summary()
        }
    
    def get_detailed_status(self):
        """Get comprehensive status"""
        account_summary = self.account_manager.get_account_summary()
        position_summary = self.position_manager.get_position_summary()
        risk_metrics = self.risk_manager.get_risk_metrics()
        
        return {
            'running': self.running,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'symbols': self.symbols,
            'stats': self.stats,
            'account': account_summary,
            'positions': list(self.position_manager.get_all_positions().values()),
            'position_summary': position_summary,
            'slot_allocation': self.position_manager.get_slot_summary(),
            'risk_metrics': risk_metrics
        }
    
    def _get_daily_pnl(self):
        """Get today's P&L"""
        today_trades = self._get_today_trades()
        return sum(t.get('pnl', 0) for t in today_trades)
    
    def _get_today_trades(self):
        """Get today's trades"""
        all_trades = self.account_manager.get_trade_history(limit=1000)
        today = datetime.now().date()
        
        return [t for t in all_trades if self._get_trade_date(t) == today]
    
    def _get_trade_date(self, trade):
        """Extract date from trade"""
        try:
            ts = trade.get('timestamp')
            if isinstance(ts, str):
                return datetime.fromisoformat(ts.replace('Z', '+00:00')).date()
            elif isinstance(ts, (int, float)):
                return datetime.fromtimestamp(ts).date()
            elif isinstance(ts, datetime):
                return ts.date()
        except:
            pass
        return None
    
    # ============================================================================
    # CLEANUP
    # ============================================================================
    
    def cleanup(self):
        """Cleanup resources"""
        logger.info("Cleaning up trading engine...")
        
        if self.running:
            self.stop()
        
        self.position_manager.cleanup()
        self.account_manager.cleanup()
        
        logger.info("Cleanup complete")