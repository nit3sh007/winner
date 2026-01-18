# # trading/account_manager.py
# """
# Unified Account Manager - Manages balance, trades, P&L, and performance metrics
# Merges: balance_manager.py + portfolio_manager.py + pnl_tracker.py
# """
# import logging
# import threading
# import time
# import statistics
# from datetime import datetime, timedelta
# from typing import Dict, List, Optional

# from app_config import AppConfig

# logger = logging.getLogger(__name__)


# class AccountManager:
#     """
#     Unified account management - balance, trades, P&L, and performance
#     Single source of truth for account state
#     """
    
#     def __init__(self, client, position_manager, use_futures=None, config=None):
#         self.client = client
#         self.position_manager = position_manager
#         self.use_futures = use_futures if use_futures is not None else AppConfig.USE_FUTURES
#         self.config = config
        
#         # Balance data
#         self.initial_balance = None
#         self.current_balance = None
#         self.available_balance = None
#         self.total_balance = None
        
#         # Trade history
#         self.trades = []  # All completed trades
        
#         # Daily statistics
#         self.daily_stats = {}
        
#         # Equity curve
#         self.equity_curve = []
        
#         # Performance metrics (cached)
#         self.win_rate = 0.0
#         self.profit_factor = 0.0
#         self.max_drawdown = 0.0
#         self.sharpe_ratio = 0.0
        
#         # Threading
#         self.update_thread = None
#         self.running = False
#         self.shutdown_event = None
#         self.last_update = None
        
#         logger.info(f"AccountManager initialized for {self._get_market_type()}")
    
#     def _get_market_type(self):
#         """Get market type name"""
#         return "FUTURES" if self.use_futures else "SPOT"
    
#     # ============================================================================
#     # BALANCE MANAGEMENT
#     # ============================================================================
    
#     def initialize_balance(self):
#         """Initialize balance from exchange"""
#         try:
#             if self.use_futures:
#                 account_info = self.client.futures_account()
#                 self.current_balance = float(account_info['availableBalance'])
#                 self.total_balance = float(account_info['totalWalletBalance'])
#                 self.available_balance = float(account_info['availableBalance'])
#             else:
#                 account_info = self.client.get_account()
#                 for balance in account_info['balances']:
#                     if balance['asset'] == 'USDT':
#                         self.current_balance = float(balance['free'])
#                         self.total_balance = float(balance['free']) + float(balance['locked'])
#                         self.available_balance = float(balance['free'])
#                         break
            
#             # Set initial balance
#             if self.initial_balance is None:
#                 self.initial_balance = self.current_balance
            
#             # Set minimum balance from config
#             if self.config and self.config.MIN_BALANCE is None:
#                 min_pct = getattr(self.config, 'MIN_BALANCE_PERCENTAGE', 0.1)
#                 self.config.MIN_BALANCE = self.initial_balance * min_pct
            
#             self.last_update = datetime.now()
            
#             logger.info(f"Balance initialized: Current=${self.current_balance:.2f}, "
#                        f"Total=${self.total_balance:.2f}")
            
#             # Record initial equity point
#             self._record_equity_point()
            
#             return True
            
#         except Exception as e:
#             logger.error(f"Error initializing balance: {e}")
#             return False
    
#     def update_balance(self):
#         """Update balance from exchange"""
#         try:
#             if self.use_futures:
#                 account_info = self.client.futures_account()
#                 self.current_balance = float(account_info['availableBalance'])
#                 self.total_balance = float(account_info['totalWalletBalance'])
#                 self.available_balance = float(account_info['availableBalance'])
#             else:
#                 account_info = self.client.get_account()
#                 for balance in account_info['balances']:
#                     if balance['asset'] == 'USDT':
#                         self.current_balance = float(balance['free'])
#                         self.total_balance = float(balance['free']) + float(balance['locked'])
#                         self.available_balance = float(balance['free'])
#                         break
            
#             self.last_update = datetime.now()
            
#             # Record equity point
#             self._record_equity_point()
            
#             logger.debug(f"Balance updated: ${self.current_balance:.2f}")
#             return True
            
#         except Exception as e:
#             logger.error(f"Error updating balance: {e}")
#             return False
    
#     def _record_equity_point(self):
#         """Record current equity point"""
#         unrealized_pnl = self.position_manager.get_total_unrealized_pnl()
#         total_equity = self.total_balance + unrealized_pnl
        
#         equity_point = {
#             'timestamp': datetime.now(),
#             'balance': self.current_balance,
#             'total_balance': self.total_balance,
#             'unrealized_pnl': unrealized_pnl,
#             'total_equity': total_equity
#         }
        
#         self.equity_curve.append(equity_point)
        
#         # Keep only last 10,000 points (approx 7 days at 1min intervals)
#         if len(self.equity_curve) > 10000:
#             self.equity_curve = self.equity_curve[-10000:]
        
#         # Update daily stats
#         self._update_daily_stats(equity_point)
    
#     def _update_daily_stats(self, equity_point):
#         """Update daily statistics"""
#         date = equity_point['timestamp'].date()
        
#         if date not in self.daily_stats:
#             self.daily_stats[date] = {
#                 'starting_balance': equity_point['balance'],
#                 'ending_balance': equity_point['balance'],
#                 'trades': 0,
#                 'volume': 0,
#                 'pnl': 0,
#                 'fees': 0,
#                 'winning_trades': 0,
#                 'losing_trades': 0,
#                 'max_equity': equity_point['total_equity'],
#                 'min_equity': equity_point['total_equity']
#             }
        
#         stats = self.daily_stats[date]
#         stats['ending_balance'] = equity_point['balance']
#         stats['max_equity'] = max(stats['max_equity'], equity_point['total_equity'])
#         stats['min_equity'] = min(stats['min_equity'], equity_point['total_equity'])
    
#     # ============================================================================
#     # TRADE RECORDING
#     # ============================================================================
    
#     def record_trade(self, trade_data):
#         """
#         Record a completed trade
#         trade_data should contain: symbol, side, quantity, entry_price, exit_price, pnl, fees, etc.
#         """
#         trade_record = {
#             'timestamp': datetime.now(),
#             'symbol': trade_data['symbol'],
#             'side': trade_data['side'],
#             'quantity': trade_data['quantity'],
#             'entry_price': trade_data.get('entry_price', 0),
#             'exit_price': trade_data.get('exit_price', trade_data.get('price', 0)),
#             'pnl': trade_data['pnl'],
#             'fees': trade_data.get('fees', 0),
#             'duration': trade_data.get('duration', 0),
#             'reason': trade_data.get('reason', 'manual')
#         }
        
#         self.trades.append(trade_record)
        
#         # Update daily statistics
#         date = trade_record['timestamp'].date()
#         if date not in self.daily_stats:
#             self.daily_stats[date] = {
#                 'starting_balance': self.current_balance,
#                 'ending_balance': self.current_balance,
#                 'trades': 0,
#                 'volume': 0,
#                 'pnl': 0,
#                 'fees': 0,
#                 'winning_trades': 0,
#                 'losing_trades': 0,
#                 'max_equity': self.current_balance,
#                 'min_equity': self.current_balance
#             }
        
#         stats = self.daily_stats[date]
#         stats['trades'] += 1
#         stats['volume'] += trade_record['quantity'] * trade_record['exit_price']
#         stats['pnl'] += trade_record['pnl']
#         stats['fees'] += trade_record['fees']
        
#         if trade_record['pnl'] > 0:
#             stats['winning_trades'] += 1
#         else:
#             stats['losing_trades'] += 1
        
#         # Recalculate performance metrics
#         self._calculate_performance_metrics()
        
#         logger.info(f"Trade recorded: {trade_data['symbol']} {trade_data['side']} "
#                    f"P&L: {trade_data['pnl']:.2f}")
        
#         # Keep only last 5000 trades
#         if len(self.trades) > 5000:
#             self.trades = self.trades[-5000:]
    
#     # ============================================================================
#     # PERFORMANCE METRICS
#     # ============================================================================
    
#     def _calculate_performance_metrics(self):
#         """Calculate and cache performance metrics"""
#         if not self.trades:
#             return
        
#         # Win rate
#         winning_trades = sum(1 for t in self.trades if t['pnl'] > 0)
#         total_trades = len(self.trades)
#         self.win_rate = winning_trades / total_trades if total_trades > 0 else 0
        
#         # Profit factor
#         total_profit = sum(t['pnl'] for t in self.trades if t['pnl'] > 0)
#         total_loss = abs(sum(t['pnl'] for t in self.trades if t['pnl'] < 0))
#         self.profit_factor = total_profit / total_loss if total_loss > 0 else float('inf')
        
#         # Maximum drawdown
#         self.max_drawdown = self._calculate_max_drawdown()
        
#         # Sharpe ratio (if enough data)
#         if len(self.equity_curve) > 30:
#             self.sharpe_ratio = self._calculate_sharpe_ratio()
    
#     def _calculate_max_drawdown(self):
#         """Calculate maximum drawdown from equity curve"""
#         if not self.equity_curve:
#             return 0.0
        
#         peak_equity = self.equity_curve[0]['total_equity']
#         max_dd = 0.0
        
#         for point in self.equity_curve:
#             equity = point['total_equity']
#             if equity > peak_equity:
#                 peak_equity = equity
            
#             drawdown = (peak_equity - equity) / peak_equity if peak_equity > 0 else 0
#             max_dd = max(max_dd, drawdown)
        
#         return max_dd
    
#     def _calculate_sharpe_ratio(self):
#         """Calculate Sharpe ratio from equity curve"""
#         if len(self.equity_curve) < 30:
#             return 0.0
        
#         daily_returns = []
#         for i in range(1, len(self.equity_curve)):
#             prev_equity = self.equity_curve[i-1]['total_equity']
#             curr_equity = self.equity_curve[i]['total_equity']
            
#             if prev_equity > 0:
#                 ret = (curr_equity - prev_equity) / prev_equity
#                 daily_returns.append(ret)
        
#         if len(daily_returns) < 2:
#             return 0.0
        
#         try:
#             avg_return = statistics.mean(daily_returns)
#             std_return = statistics.stdev(daily_returns)
            
#             if std_return > 0:
#                 # Annualized Sharpe (assuming daily data)
#                 sharpe = (avg_return / std_return) * (252 ** 0.5)
#                 return sharpe
#         except:
#             pass
        
#         return 0.0
    
#     def get_performance_metrics(self):
#         """Get comprehensive performance metrics"""
#         if not self.trades:
#             return {
#                 'total_trades': 0,
#                 'win_rate': 0,
#                 'profit_factor': 0,
#                 'max_drawdown': 0,
#                 'sharpe_ratio': 0
#             }
        
#         winning_trades = [t for t in self.trades if t['pnl'] > 0]
#         losing_trades = [t for t in self.trades if t['pnl'] < 0]
        
#         total_profit = sum(t['pnl'] for t in winning_trades)
#         total_loss = abs(sum(t['pnl'] for t in losing_trades))
        
#         avg_win = total_profit / len(winning_trades) if winning_trades else 0
#         avg_loss = total_loss / len(losing_trades) if losing_trades else 0
        
#         return {
#             'total_trades': len(self.trades),
#             'winning_trades': len(winning_trades),
#             'losing_trades': len(losing_trades),
#             'win_rate': self.win_rate,
#             'profit_factor': self.profit_factor,
#             'max_drawdown': self.max_drawdown,
#             'sharpe_ratio': self.sharpe_ratio,
#             'avg_win': avg_win,
#             'avg_loss': avg_loss,
#             'total_profit': total_profit,
#             'total_loss': total_loss,
#             'net_profit': total_profit - total_loss,
#             'avg_trade_pnl': sum(t['pnl'] for t in self.trades) / len(self.trades),
#             'best_trade': max(self.trades, key=lambda t: t['pnl']) if self.trades else None,
#             'worst_trade': min(self.trades, key=lambda t: t['pnl']) if self.trades else None
#         }
    
#     # ============================================================================
#     # SUMMARY & REPORTING
#     # ============================================================================
    
#     def get_account_summary(self):
#         """Get comprehensive account summary"""
#         unrealized_pnl = self.position_manager.get_total_unrealized_pnl()
#         realized_pnl = sum(t['pnl'] for t in self.trades)
#         total_equity = self.total_balance + unrealized_pnl if self.total_balance else 0
        
#         return {
#             'balance': {
#                 'initial_balance': self.initial_balance or 0,
#                 'current_balance': self.current_balance or 0,
#                 'available_balance': self.available_balance or 0,
#                 'total_balance': self.total_balance or 0,
#                 'balance_change': (self.current_balance - self.initial_balance) if self.initial_balance and self.current_balance else 0,
#                 'balance_change_percent': ((self.current_balance / self.initial_balance) - 1) * 100 if self.initial_balance and self.current_balance else 0
#             },
#             'pnl': {
#                 'unrealized_pnl': unrealized_pnl,
#                 'realized_pnl': realized_pnl,
#                 'total_pnl': unrealized_pnl + realized_pnl
#             },
#             'equity': {
#                 'total_equity': total_equity,
#                 'equity_change': total_equity - self.initial_balance if self.initial_balance else 0,
#                 'equity_change_percent': ((total_equity / self.initial_balance) - 1) * 100 if self.initial_balance else 0
#             },
#             'performance': self.get_performance_metrics(),
#             'last_update': self.last_update.isoformat() if self.last_update else None
#         }
    
#     def get_portfolio_summary(self):
#         """Get portfolio summary (alias for backward compatibility)"""
#         summary = self.get_account_summary()
        
#         return {
#             'initial_balance': summary['balance']['initial_balance'],
#             'current_balance': summary['balance']['current_balance'],
#             'equity': summary['equity']['total_equity'],
#             'total_return': summary['equity']['equity_change_percent'] / 100 if summary['equity']['equity_change_percent'] else 0,
#             'unrealized_pnl': summary['pnl']['unrealized_pnl'],
#             'realized_pnl': summary['pnl']['realized_pnl'],
#             'performance_metrics': summary['performance'],
#             'last_update': datetime.now()
#         }
    
#     def get_equity_curve(self, days=30):
#         """Get equity curve data for last N days"""
#         if not self.equity_curve:
#             return []
        
#         cutoff = datetime.now() - timedelta(days=days)
#         return [
#             {
#                 'timestamp': point['timestamp'].isoformat(),
#                 'balance': point['balance'],
#                 'total_equity': point['total_equity'],
#                 'unrealized_pnl': point['unrealized_pnl']
#             }
#             for point in self.equity_curve
#             if point['timestamp'] >= cutoff
#         ]
    
#     def get_daily_performance(self, days=30):
#         """Get daily performance summary"""
#         cutoff = (datetime.now() - timedelta(days=days)).date()
        
#         daily_data = []
#         for date, stats in sorted(self.daily_stats.items()):
#             if date >= cutoff:
#                 daily_data.append({
#                     'date': date.strftime('%Y-%m-%d'),
#                     'trades': stats['trades'],
#                     'pnl': stats['pnl'],
#                     'win_rate': stats['winning_trades'] / max(1, stats['trades']),
#                     'volume': stats['volume'],
#                     'fees': stats['fees'],
#                     'starting_balance': stats['starting_balance'],
#                     'ending_balance': stats['ending_balance']
#                 })
        
#         return daily_data
    
#     def get_trade_history(self, limit=50):
#         """Get recent trade history"""
#         return self.trades[-limit:] if limit else self.trades.copy()
    
#     # ============================================================================
#     # BALANCE CHECKS
#     # ============================================================================
    
#     def can_trade(self):
#         """Check if account has sufficient balance to trade"""
#         if not self.config or not self.current_balance:
#             return False
        
#         min_balance = self.config.MIN_BALANCE or (self.initial_balance * 0.1)
#         return self.current_balance >= min_balance
    
#     def get_available_for_trade(self):
#         """Get balance available for trading (with safety buffer)"""
#         if not self.current_balance:
#             return 0
        
#         # Reserve 5% for fees and emergencies
#         reserved_pct = 0.05
#         available = self.current_balance * (1 - reserved_pct)
        
#         return max(0, available)
    
#     def check_risk_limits(self):
#         """Check if account is within risk limits"""
#         if not self.initial_balance or not self.current_balance:
#             return True
        
#         # Check max drawdown
#         drawdown = (self.initial_balance - self.current_balance) / self.initial_balance
#         if self.config and drawdown > self.config.MAX_DRAWDOWN:
#             logger.warning(f"Max drawdown exceeded: {drawdown:.2%}")
#             return False
        
#         # Check daily loss
#         today = datetime.now().date()
#         if today in self.daily_stats:
#             daily_loss = abs(min(0, self.daily_stats[today]['pnl']))
#             daily_loss_pct = daily_loss / self.initial_balance
            
#             if self.config and daily_loss_pct > self.config.MAX_DAILY_LOSS:
#                 logger.warning(f"Max daily loss exceeded: {daily_loss_pct:.2%}")
#                 return False
        
#         return True
    
#     # ============================================================================
#     # AUTO-UPDATE THREAD
#     # ============================================================================
    
#     def start_auto_updates(self, interval=60):
#         """Start automatic balance updates"""
#         if self.running:
#             logger.warning("Auto-updates already running")
#             return
        
#         # Use config interval if available
#         if self.config and hasattr(self.config, 'BALANCE_UPDATE_INTERVAL'):
#             interval = self.config.BALANCE_UPDATE_INTERVAL
        
#         self.running = True
#         self.shutdown_event = threading.Event()
        
#         def update_loop():
#             while self.running and not self.shutdown_event.is_set():
#                 try:
#                     self.update_balance()
#                     self.shutdown_event.wait(interval)
#                 except Exception as e:
#                     logger.error(f"Error in balance update loop: {e}")
#                     time.sleep(10)
            
#             logger.info("Balance auto-update stopped")
        
#         self.update_thread = threading.Thread(target=update_loop, daemon=True)
#         self.update_thread.start()
        
#         logger.info(f"Balance auto-updates started (interval: {interval}s)")
    
#     def stop_auto_updates(self):
#         """Stop automatic balance updates"""
#         if not self.running:
#             return
        
#         self.running = False
#         if self.shutdown_event:
#             self.shutdown_event.set()
        
#         if self.update_thread and self.update_thread.is_alive():
#             self.update_thread.join(timeout=5)
        
#         logger.info("Balance auto-updates stopped")
    
#     # ============================================================================
#     # CLEANUP
#     # ============================================================================
    
#     def cleanup(self):
#         """Cleanup resources"""
#         self.stop_auto_updates()
#         logger.info("AccountManager cleanup complete")

# trading/managers/account_manager.py
"""
Account Manager - Updated for 3-Slot Signal Reversal System
Manages balance, trades, P&L, and performance metrics
"""
import logging
import threading
import time
import statistics
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from app_config import AppConfig

logger = logging.getLogger(__name__)


class AccountManager:
    """
    Unified account management for 3-slot trading system
    """
    
    def __init__(self, client, position_manager, use_futures=None, config=None):
        self.client = client
        self.position_manager = position_manager
        self.use_futures = use_futures if use_futures is not None else AppConfig.USE_FUTURES
        self.config = config
        
        # Balance data
        self.initial_balance = None
        self.current_balance = None
        self.available_balance = None
        self.total_balance = None
        
        # Trade history
        self.trades = []
        self.reversal_trades = []  # Track reversal-specific trades
        
        # Daily statistics
        self.daily_stats = {}
        
        # Equity curve
        self.equity_curve = []
        
        # Performance metrics (cached)
        self.win_rate = 0.0
        self.profit_factor = 0.0
        self.max_drawdown = 0.0
        self.sharpe_ratio = 0.0
        
        # 3-Slot specific metrics
        self.slot_performance = {
            'slot_1': {'trades': 0, 'pnl': 0, 'reversals': 0},
            'slot_2': {'trades': 0, 'pnl': 0, 'reversals': 0},
            'slot_3': {'trades': 0, 'pnl': 0, 'reversals': 0}
        }
        
        # Threading
        self.update_thread = None
        self.running = False
        self.shutdown_event = None
        self.last_update = None
        
        logger.info(f"AccountManager initialized for 3-slot {self._get_market_type()} trading")
    
    def _get_market_type(self):
        return "FUTURES" if self.use_futures else "SPOT"
    
    # ============================================================================
    # BALANCE MANAGEMENT
    # ============================================================================
    
    def initialize_balance(self):
        """Initialize balance from exchange"""
        try:
            if self.use_futures:
                account_info = self.client.futures_account()
                self.current_balance = float(account_info['availableBalance'])
                self.total_balance = float(account_info['totalWalletBalance'])
                self.available_balance = float(account_info['availableBalance'])
            else:
                account_info = self.client.get_account()
                for balance in account_info['balances']:
                    if balance['asset'] == 'USDT':
                        self.current_balance = float(balance['free'])
                        self.total_balance = float(balance['free']) + float(balance['locked'])
                        self.available_balance = float(balance['free'])
                        break
            
            # Set initial balance
            if self.initial_balance is None:
                self.initial_balance = self.current_balance
            
            # Set minimum balance from config
            if self.config and self.config.MIN_BALANCE is None:
                min_pct = getattr(self.config, 'MIN_BALANCE_PERCENTAGE', 0.1)
                self.config.MIN_BALANCE = self.initial_balance * min_pct
            
            self.last_update = datetime.now()
            
            logger.info(f"💰 Balance initialized: ${self.current_balance:.2f}")
            logger.info(f"📊 Initial balance set: ${self.initial_balance:.2f}")
            
            # Record initial equity point
            self._record_equity_point()
            
            return True
            
        except Exception as e:
            logger.error(f"Error initializing balance: {e}")
            return False
    
    def update_balance(self):
        """Update balance from exchange"""
        try:
            if self.use_futures:
                account_info = self.client.futures_account()
                self.current_balance = float(account_info['availableBalance'])
                self.total_balance = float(account_info['totalWalletBalance'])
                self.available_balance = float(account_info['availableBalance'])
            else:
                account_info = self.client.get_account()
                for balance in account_info['balances']:
                    if balance['asset'] == 'USDT':
                        self.current_balance = float(balance['free'])
                        self.total_balance = float(balance['free']) + float(balance['locked'])
                        self.available_balance = float(balance['free'])
                        break
            
            self.last_update = datetime.now()
            self._record_equity_point()
            
            logger.debug(f"Balance updated: ${self.current_balance:.2f}")
            return True
            
        except Exception as e:
            logger.error(f"Error updating balance: {e}")
            return False
    
    def _record_equity_point(self):
        """Record current equity point"""
        unrealized_pnl = self.position_manager.get_total_unrealized_pnl()
        total_equity = self.total_balance + unrealized_pnl if self.total_balance else 0
        
        equity_point = {
            'timestamp': datetime.now(),
            'balance': self.current_balance,
            'total_balance': self.total_balance,
            'unrealized_pnl': unrealized_pnl,
            'total_equity': total_equity,
            'open_positions': self.position_manager.get_position_count()
        }
        
        self.equity_curve.append(equity_point)
        
        # Keep only last 10,000 points
        if len(self.equity_curve) > 10000:
            self.equity_curve = self.equity_curve[-10000:]
        
        self._update_daily_stats(equity_point)
    
    def _update_daily_stats(self, equity_point):
        """Update daily statistics"""
        date = equity_point['timestamp'].date()
        
        if date not in self.daily_stats:
            self.daily_stats[date] = {
                'starting_balance': equity_point['balance'],
                'ending_balance': equity_point['balance'],
                'trades': 0,
                'volume': 0,
                'pnl': 0,
                'fees': 0,
                'winning_trades': 0,
                'losing_trades': 0,
                'reversals': 0,
                'max_equity': equity_point['total_equity'],
                'min_equity': equity_point['total_equity']
            }
        
        stats = self.daily_stats[date]
        stats['ending_balance'] = equity_point['balance']
        stats['max_equity'] = max(stats['max_equity'], equity_point['total_equity'])
        stats['min_equity'] = min(stats['min_equity'], equity_point['total_equity'])
    
    # ============================================================================
    # TRADE RECORDING (3-SLOT ENHANCED)
    # ============================================================================
    
    def record_trade(self, trade_data: Dict):
        """
        Record a completed trade with slot information
        
        Args:
            trade_data: Dict containing:
                - symbol, side, quantity, entry_price, exit_price
                - pnl, fees, duration, reason
                - slot (optional): which slot the trade was in
                - is_reversal (optional): if this was a reversal trade
        """
        trade_record = {
            'timestamp': datetime.now(),
            'symbol': trade_data['symbol'],
            'side': trade_data['side'],
            'quantity': trade_data['quantity'],
            'entry_price': trade_data.get('entry_price', 0),
            'exit_price': trade_data.get('exit_price', trade_data.get('price', 0)),
            'pnl': trade_data['pnl'],
            'fees': trade_data.get('fees', 0),
            'duration': trade_data.get('duration', 0),
            'reason': trade_data.get('reason', 'manual'),
            'slot': trade_data.get('slot', None),
            'is_reversal': trade_data.get('is_reversal', False)
        }
        
        self.trades.append(trade_record)
        
        # Track reversal trades separately
        if trade_record['is_reversal']:
            self.reversal_trades.append(trade_record)
        
        # Update slot performance
        if trade_record['slot']:
            slot_name = trade_record['slot']
            if slot_name in self.slot_performance:
                self.slot_performance[slot_name]['trades'] += 1
                self.slot_performance[slot_name]['pnl'] += trade_record['pnl']
                if trade_record['is_reversal']:
                    self.slot_performance[slot_name]['reversals'] += 1
        
        # Update daily statistics
        date = trade_record['timestamp'].date()
        if date not in self.daily_stats:
            self.daily_stats[date] = {
                'starting_balance': self.current_balance,
                'ending_balance': self.current_balance,
                'trades': 0,
                'volume': 0,
                'pnl': 0,
                'fees': 0,
                'winning_trades': 0,
                'losing_trades': 0,
                'reversals': 0,
                'max_equity': self.current_balance,
                'min_equity': self.current_balance
            }
        
        stats = self.daily_stats[date]
        stats['trades'] += 1
        stats['volume'] += trade_record['quantity'] * trade_record['exit_price']
        stats['pnl'] += trade_record['pnl']
        stats['fees'] += trade_record['fees']
        
        if trade_record['pnl'] > 0:
            stats['winning_trades'] += 1
        else:
            stats['losing_trades'] += 1
        
        if trade_record['is_reversal']:
            stats['reversals'] += 1
        
        # Recalculate performance metrics
        self._calculate_performance_metrics()
        
        # Log trade
        pnl_emoji = "💰" if trade_record['pnl'] > 0 else "📉"
        reversal_tag = "🔄 REVERSAL" if trade_record['is_reversal'] else ""
        
        logger.info(f"{pnl_emoji} Trade recorded: {trade_data['symbol']} {trade_data['side']} "
                   f"P&L: ${trade_data['pnl']:.2f} {reversal_tag}")
        
        # Keep only last 5000 trades
        if len(self.trades) > 5000:
            self.trades = self.trades[-5000:]
    
    # ============================================================================
    # PERFORMANCE METRICS
    # ============================================================================
    
    def _calculate_performance_metrics(self):
        """Calculate and cache performance metrics"""
        if not self.trades:
            return
        
        # Win rate
        winning_trades = sum(1 for t in self.trades if t['pnl'] > 0)
        total_trades = len(self.trades)
        self.win_rate = winning_trades / total_trades if total_trades > 0 else 0
        
        # Profit factor
        total_profit = sum(t['pnl'] for t in self.trades if t['pnl'] > 0)
        total_loss = abs(sum(t['pnl'] for t in self.trades if t['pnl'] < 0))
        self.profit_factor = total_profit / total_loss if total_loss > 0 else float('inf')
        
        # Maximum drawdown
        self.max_drawdown = self._calculate_max_drawdown()
        
        # Sharpe ratio
        if len(self.equity_curve) > 30:
            self.sharpe_ratio = self._calculate_sharpe_ratio()
    
    def _calculate_max_drawdown(self):
        """Calculate maximum drawdown"""
        if not self.equity_curve:
            return 0.0
        
        peak_equity = self.equity_curve[0]['total_equity']
        max_dd = 0.0
        
        for point in self.equity_curve:
            equity = point['total_equity']
            if equity > peak_equity:
                peak_equity = equity
            
            drawdown = (peak_equity - equity) / peak_equity if peak_equity > 0 else 0
            max_dd = max(max_dd, drawdown)
        
        return max_dd
    
    def _calculate_sharpe_ratio(self):
        """Calculate Sharpe ratio"""
        if len(self.equity_curve) < 30:
            return 0.0
        
        daily_returns = []
        for i in range(1, len(self.equity_curve)):
            prev_equity = self.equity_curve[i-1]['total_equity']
            curr_equity = self.equity_curve[i]['total_equity']
            
            if prev_equity > 0:
                ret = (curr_equity - prev_equity) / prev_equity
                daily_returns.append(ret)
        
        if len(daily_returns) < 2:
            return 0.0
        
        try:
            avg_return = statistics.mean(daily_returns)
            std_return = statistics.stdev(daily_returns)
            
            if std_return > 0:
                sharpe = (avg_return / std_return) * (252 ** 0.5)
                return sharpe
        except:
            pass
        
        return 0.0
    
    def get_performance_metrics(self):
        """Get comprehensive performance metrics"""
        if not self.trades:
            return {
                'total_trades': 0,
                'win_rate': 0,
                'profit_factor': 0,
                'max_drawdown': 0,
                'sharpe_ratio': 0,
                'reversal_trades': 0,
                'reversal_win_rate': 0
            }
        
        winning_trades = [t for t in self.trades if t['pnl'] > 0]
        losing_trades = [t for t in self.trades if t['pnl'] < 0]
        
        total_profit = sum(t['pnl'] for t in winning_trades)
        total_loss = abs(sum(t['pnl'] for t in losing_trades))
        
        avg_win = total_profit / len(winning_trades) if winning_trades else 0
        avg_loss = total_loss / len(losing_trades) if losing_trades else 0
        
        # Reversal metrics
        reversal_count = len(self.reversal_trades)
        reversal_wins = sum(1 for t in self.reversal_trades if t['pnl'] > 0)
        reversal_win_rate = reversal_wins / reversal_count if reversal_count > 0 else 0
        
        return {
            'total_trades': len(self.trades),
            'winning_trades': len(winning_trades),
            'losing_trades': len(losing_trades),
            'win_rate': self.win_rate,
            'profit_factor': self.profit_factor,
            'max_drawdown': self.max_drawdown,
            'sharpe_ratio': self.sharpe_ratio,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'total_profit': total_profit,
            'total_loss': total_loss,
            'net_profit': total_profit - total_loss,
            'avg_trade_pnl': sum(t['pnl'] for t in self.trades) / len(self.trades),
            'best_trade': max(self.trades, key=lambda t: t['pnl']) if self.trades else None,
            'worst_trade': min(self.trades, key=lambda t: t['pnl']) if self.trades else None,
            'reversal_trades': reversal_count,
            'reversal_win_rate': reversal_win_rate,
            'reversal_pnl': sum(t['pnl'] for t in self.reversal_trades)
        }
    
    def get_slot_performance(self):
        """Get performance breakdown by slot"""
        return self.slot_performance.copy()
    
    # ============================================================================
    # SUMMARY & REPORTING
    # ============================================================================
    
    def get_account_summary(self):
        """Get comprehensive account summary"""
        unrealized_pnl = self.position_manager.get_total_unrealized_pnl()
        realized_pnl = sum(t['pnl'] for t in self.trades)
        total_equity = self.total_balance + unrealized_pnl if self.total_balance else 0
        
        return {
            'balance': {
                'initial_balance': self.initial_balance or 0,
                'current_balance': self.current_balance or 0,
                'available_balance': self.available_balance or 0,
                'total_balance': self.total_balance or 0,
                'balance_change': (self.current_balance - self.initial_balance) if self.initial_balance and self.current_balance else 0,
                'balance_change_percent': ((self.current_balance / self.initial_balance) - 1) * 100 if self.initial_balance and self.current_balance else 0
            },
            'pnl': {
                'unrealized_pnl': unrealized_pnl,
                'realized_pnl': realized_pnl,
                'total_pnl': unrealized_pnl + realized_pnl
            },
            'equity': {
                'total_equity': total_equity,
                'equity_change': total_equity - self.initial_balance if self.initial_balance else 0,
                'equity_change_percent': ((total_equity / self.initial_balance) - 1) * 100 if self.initial_balance else 0
            },
            'performance': self.get_performance_metrics(),
            'slot_performance': self.get_slot_performance(),
            'last_update': self.last_update.isoformat() if self.last_update else None
        }
    
    def get_equity_curve(self, days=30):
        """Get equity curve data"""
        if not self.equity_curve:
            return []
        
        cutoff = datetime.now() - timedelta(days=days)
        return [
            {
                'timestamp': point['timestamp'].isoformat(),
                'balance': point['balance'],
                'total_equity': point['total_equity'],
                'unrealized_pnl': point['unrealized_pnl'],
                'open_positions': point.get('open_positions', 0)
            }
            for point in self.equity_curve
            if point['timestamp'] >= cutoff
        ]
    
    def get_daily_performance(self, days=30):
        """Get daily performance summary"""
        cutoff = (datetime.now() - timedelta(days=days)).date()
        
        daily_data = []
        for date, stats in sorted(self.daily_stats.items()):
            if date >= cutoff:
                daily_data.append({
                    'date': date.strftime('%Y-%m-%d'),
                    'trades': stats['trades'],
                    'pnl': stats['pnl'],
                    'win_rate': stats['winning_trades'] / max(1, stats['trades']),
                    'volume': stats['volume'],
                    'fees': stats['fees'],
                    'reversals': stats.get('reversals', 0),
                    'starting_balance': stats['starting_balance'],
                    'ending_balance': stats['ending_balance']
                })
        
        return daily_data
    
    def get_trade_history(self, limit=50):
        """Get recent trade history"""
        return self.trades[-limit:] if limit else self.trades.copy()
    
    # ============================================================================
    # BALANCE CHECKS
    # ============================================================================
    
    def can_trade(self):
        """Check if account has sufficient balance"""
        if not self.config or not self.current_balance:
            return False
        
        min_balance = self.config.MIN_BALANCE or (self.initial_balance * 0.1 if self.initial_balance else 0)
        return self.current_balance >= min_balance
    
    def get_available_for_trade(self):
        """Get balance available for trading"""
        if not self.current_balance:
            return 0
        
        # Reserve 5% for fees
        reserved_pct = 0.05
        available = self.current_balance * (1 - reserved_pct)
        
        return max(0, available)
    
    def check_risk_limits(self):
        """Check if account is within risk limits"""
        if not self.initial_balance or not self.current_balance:
            return True
        
        # Check max drawdown
        drawdown = (self.initial_balance - self.current_balance) / self.initial_balance
        if self.config and drawdown > self.config.MAX_DRAWDOWN:
            logger.warning(f"Max drawdown exceeded: {drawdown:.2%}")
            return False
        
        # Check daily loss
        today = datetime.now().date()
        if today in self.daily_stats:
            daily_loss = abs(min(0, self.daily_stats[today]['pnl']))
            daily_loss_pct = daily_loss / self.initial_balance
            
            if self.config and daily_loss_pct > self.config.MAX_DAILY_LOSS:
                logger.warning(f"Max daily loss exceeded: {daily_loss_pct:.2%}")
                return False
        
        return True
    
    # ============================================================================
    # AUTO-UPDATE THREAD
    # ============================================================================
    
    def start_auto_updates(self, interval=60):
        """Start automatic balance updates"""
        if self.running:
            return
        
        if self.config and hasattr(self.config, 'BALANCE_UPDATE_INTERVAL'):
            interval = self.config.BALANCE_UPDATE_INTERVAL
        
        self.running = True
        self.shutdown_event = threading.Event()
        
        def update_loop():
            while self.running and not self.shutdown_event.is_set():
                try:
                    self.update_balance()
                    self.shutdown_event.wait(interval)
                except Exception as e:
                    logger.error(f"Error in balance update: {e}")
                    time.sleep(10)
        
        self.update_thread = threading.Thread(target=update_loop, daemon=True)
        self.update_thread.start()
        logger.info(f"Balance auto-updates started ({interval}s interval)")
    
    def stop_auto_updates(self):
        """Stop automatic balance updates"""
        if not self.running:
            return
        
        self.running = False
        if self.shutdown_event:
            self.shutdown_event.set()
        
        if self.update_thread and self.update_thread.is_alive():
            self.update_thread.join(timeout=5)
        
        logger.info("Balance auto-updates stopped")
    
    # ============================================================================
    # CLEANUP
    # ============================================================================
    
    def cleanup(self):
        """Cleanup resources"""
        self.stop_auto_updates()
        logger.info("AccountManager cleanup complete")