# # trading/risk_manager.py
# """
# Risk Manager - Handles all risk management and position sizing
# Updated to use unified AccountManager
# """
# import logging
# from datetime import datetime, timedelta

# from app_config import AppConfig

# logger = logging.getLogger(__name__)


# class RiskManager:
#     """
#     Manages trading risk, position sizing, and safety checks
#     """
    
#     def __init__(self, account_manager, config):
#         """
#         Initialize risk manager
        
#         Args:
#             account_manager: AccountManager instance (unified balance/P&L/trades)
#             config: TradingConfig instance
#         """
#         self.account_manager = account_manager
#         self.config = config
        
#         # Daily tracking
#         self.daily_pnl = 0
#         self.daily_trades = 0
#         self.consecutive_losses = 0
#         self.last_trade_pnl = 0
#         self.last_reset_time = datetime.now()
        
#         # Risk metrics
#         self.max_drawdown = 0
#         self.initial_balance = None
        
#         logger.info("RiskManager initialized with AccountManager")
    
#     # ============================================================================
#     # INITIALIZATION
#     # ============================================================================
    
#     def update_initial_balance(self):
#         """Update initial balance from account manager"""
#         account_summary = self.account_manager.get_account_summary()
#         if account_summary['balance']['initial_balance']:
#             self.initial_balance = account_summary['balance']['initial_balance']
#             logger.info(f"Initial balance set: ${self.initial_balance:.2f}")
    
#     def reset_daily_stats(self):
#         """Reset daily statistics at start of new day"""
#         now = datetime.now()
#         if (now - self.last_reset_time).days >= 1:
#             self.daily_pnl = 0
#             self.daily_trades = 0
#             self.consecutive_losses = 0
#             self.last_reset_time = now
#             logger.info("Daily risk statistics reset")
    
#     # ============================================================================
#     # POSITION SIZING
#     # ============================================================================
    
#     def calculate_position_size(self, symbol, price, stop_loss_price):
#         """
#         Calculate safe position size based on risk per trade
        
#         Args:
#             symbol: Trading pair
#             price: Entry price
#             stop_loss_price: Stop loss price
            
#         Returns:
#             float: Position size (quantity)
#         """
#         # Get current balance
#         account_summary = self.account_manager.get_account_summary()
#         current_balance = account_summary['balance']['current_balance']
        
#         if current_balance <= 0:
#             logger.error("Insufficient balance for position sizing")
#             return 0
        
#         # Calculate risk amount (e.g., 2% of account)
#         risk_amount = current_balance * self.config.RISK_PER_TRADE
        
#         # Calculate price difference (stop distance)
#         if stop_loss_price > price:  # Short position
#             price_diff = stop_loss_price - price
#         else:  # Long position
#             price_diff = price - stop_loss_price
        
#         if price_diff <= 0:
#             logger.error(f"Invalid stop loss price for {symbol}")
#             return 0
        
#         # Calculate position size: risk_amount / price_difference
#         position_size = risk_amount / price_diff
        
#         # Apply minimum position size
#         min_size = getattr(self.config, 'MIN_POSITION_SIZE_USD', 10) / price
#         position_size = max(position_size, min_size)
        
#         # Apply maximum position size limit
#         max_position_pct = getattr(self.config, 'MAX_POSITION_SIZE_PERCENT', 0.20)
#         max_position_value = current_balance * max_position_pct
#         max_position_size = max_position_value / price
#         position_size = min(position_size, max_position_size)
        
#         # Check if we have enough balance
#         required_capital = position_size * price
#         available = self.account_manager.get_available_for_trade()
        
#         if required_capital > available:
#             # Adjust position size to fit available balance
#             position_size = (available * 0.95) / price  # Use 95% as safety margin
#             logger.info(f"Position size adjusted to fit available balance: {position_size:.4f}")
        
#         logger.info(f"Calculated position size for {symbol}: {position_size:.4f} "
#                    f"(Risk: ${risk_amount:.2f}, Stop distance: ${price_diff:.2f})")
        
#         return position_size
    
#     # ============================================================================
#     # POSITION ENTRY CHECKS
#     # ============================================================================
    
#     def can_open_position(self, symbol):
#         """
#         Check if we can open a new position
        
#         Args:
#             symbol: Trading pair
            
#         Returns:
#             bool: True if can open, False otherwise
#         """
#         # Update initial balance if not set
#         if self.initial_balance is None:
#             self.update_initial_balance()
        
#         # Check if account has sufficient balance
#         if not self.account_manager.can_trade():
#             logger.warning("Insufficient balance - cannot open new positions")
#             return False
        
#         # Check daily loss limit
#         if self.initial_balance and self.daily_pnl <= -self.initial_balance * self.config.MAX_DAILY_LOSS:
#             logger.warning(f"Daily loss limit reached: ${abs(self.daily_pnl):.2f} - cannot open new positions")
#             return False
        
#         # Check maximum positions
#         from trading.managers.position_manager import PositionManager
#         # This is a placeholder - will be passed from trading engine
#         # For now, we'll skip this check as we don't have direct access
        
#         # Check consecutive losses
#         max_consecutive = getattr(self.config, 'MAX_CONSECUTIVE_LOSSES', 5)
#         if self.consecutive_losses >= max_consecutive:
#             logger.warning(f"Too many consecutive losses ({self.consecutive_losses}) - cooling down")
#             return False
        
#         # Check risk limits
#         if not self.account_manager.check_risk_limits():
#             logger.warning("Risk limits exceeded - cannot open new positions")
#             return False
        
#         return True
    
#     # ============================================================================
#     # POSITION EXIT CHECKS
#     # ============================================================================
    
#     def check_stop_loss(self, symbol, current_price, position):
#         """
#         Check if position should be closed due to stop loss
        
#         Args:
#             symbol: Trading pair
#             current_price: Current market price
#             position: Position dict
            
#         Returns:
#             bool: True if should close, False otherwise
#         """
#         if position.get('stop_loss') is None:
#             return False
        
#         stop_loss = position['stop_loss']
        
#         if position['side'] == 'BUY':
#             # Long position: close if price drops below stop loss
#             if current_price <= stop_loss:
#                 logger.info(f"Stop loss triggered for {symbol}: {current_price} <= {stop_loss}")
#                 return True
#         else:  # SELL
#             # Short position: close if price rises above stop loss
#             if current_price >= stop_loss:
#                 logger.info(f"Stop loss triggered for {symbol}: {current_price} >= {stop_loss}")
#                 return True
        
#         return False
    
#     def check_take_profit(self, symbol, current_price, position):
#         """
#         Check if position should be closed due to take profit
        
#         Args:
#             symbol: Trading pair
#             current_price: Current market price
#             position: Position dict
            
#         Returns:
#             bool: True if should close, False otherwise
#         """
#         if position.get('take_profit') is None:
#             return False
        
#         take_profit = position['take_profit']
        
#         if position['side'] == 'BUY':
#             # Long position: close if price rises above take profit
#             if current_price >= take_profit:
#                 logger.info(f"Take profit triggered for {symbol}: {current_price} >= {take_profit}")
#                 return True
#         else:  # SELL
#             # Short position: close if price drops below take profit
#             if current_price <= take_profit:
#                 logger.info(f"Take profit triggered for {symbol}: {current_price} <= {take_profit}")
#                 return True
        
#         return False
    
#     def check_trailing_stop(self, symbol, current_price, position):
#         """
#         Check and update trailing stop
        
#         Args:
#             symbol: Trading pair
#             current_price: Current market price
#             position: Position dict (will be modified)
            
#         Returns:
#             bool: True if should close, False otherwise
#         """
#         if not self.config.TRAILING_STOP_ENABLED or position.get('trailing_stop') is None:
#             return False
        
#         trailing_distance = position['entry_price'] * self.config.TRAILING_STOP_PERCENTAGE
        
#         # Check if position is in profit enough to activate trailing stop
#         activation_threshold = position['entry_price'] * getattr(
#             self.config, 'TRAILING_STOP_ACTIVATION', 0.02
#         )
        
#         if position['side'] == 'BUY':
#             # Long position
#             profit = current_price - position['entry_price']
            
#             # Only activate trailing stop if in sufficient profit
#             if profit < activation_threshold:
#                 return False
            
#             # Update trailing stop (moves up with price)
#             new_stop = current_price - trailing_distance
            
#             if position.get('stop_loss') is None or new_stop > position['stop_loss']:
#                 old_stop = position.get('stop_loss', 0)
#                 position['stop_loss'] = new_stop
#                 logger.info(f"Updated trailing stop for {symbol}: {old_stop:.2f} → {new_stop:.2f}")
            
#             # Check if stop triggered
#             if current_price <= position['stop_loss']:
#                 logger.info(f"Trailing stop triggered for {symbol}: {current_price} <= {position['stop_loss']}")
#                 return True
        
#         else:  # SELL (short position)
#             # Short position
#             profit = position['entry_price'] - current_price
            
#             # Only activate trailing stop if in sufficient profit
#             if profit < activation_threshold:
#                 return False
            
#             # Update trailing stop (moves down with price)
#             new_stop = current_price + trailing_distance
            
#             if position.get('stop_loss') is None or new_stop < position['stop_loss']:
#                 old_stop = position.get('stop_loss', 0)
#                 position['stop_loss'] = new_stop
#                 logger.info(f"Updated trailing stop for {symbol}: {old_stop:.2f} → {new_stop:.2f}")
            
#             # Check if stop triggered
#             if current_price >= position['stop_loss']:
#                 logger.info(f"Trailing stop triggered for {symbol}: {current_price} >= {position['stop_loss']}")
#                 return True
        
#         return False
    
#     # ============================================================================
#     # P&L TRACKING
#     # ============================================================================
    
#     def update_daily_pnl(self, pnl_change):
#         """
#         Update daily P&L and check limits
        
#         Args:
#             pnl_change: P&L from closed trade
            
#         Returns:
#             bool: True if within limits, False if limits exceeded
#         """
#         self.daily_pnl += pnl_change
#         self.last_trade_pnl = pnl_change
#         self.daily_trades += 1
        
#         # Track consecutive losses
#         if pnl_change < 0:
#             self.consecutive_losses += 1
#         else:
#             self.consecutive_losses = 0
        
#         # Update drawdown
#         if self.initial_balance is None:
#             self.update_initial_balance()
        
#         if self.initial_balance:
#             account_summary = self.account_manager.get_account_summary()
#             current_equity = account_summary['equity']['total_equity']
#             drawdown = (self.initial_balance - current_equity) / self.initial_balance
#             self.max_drawdown = max(self.max_drawdown, drawdown)
            
#             logger.info(f"Daily P&L updated: ${self.daily_pnl:.2f} | "
#                        f"Drawdown: {drawdown*100:.2f}% | "
#                        f"Consecutive losses: {self.consecutive_losses}")
            
#             # Check emergency stop conditions
#             if self.daily_pnl <= -self.initial_balance * self.config.MAX_DAILY_LOSS:
#                 logger.error(f"🚨 EMERGENCY: Daily loss limit exceeded! "
#                            f"Loss: ${abs(self.daily_pnl):.2f}")
#                 return False
            
#             if drawdown >= self.config.MAX_DRAWDOWN:
#                 logger.error(f"🚨 EMERGENCY: Maximum drawdown exceeded! "
#                            f"Drawdown: {drawdown*100:.2f}%")
#                 return False
        
#         return True
    
#     # ============================================================================
#     # REPORTING
#     # ============================================================================
    
#     def get_risk_metrics(self):
#         """Get current risk metrics"""
#         account_summary = self.account_manager.get_account_summary()
        
#         return {
#             'current_risk_level': 'HIGH' if self.consecutive_losses >= 3 else 'LOW',
#             'account_health_score': self._calculate_health_score(),
#             'daily_pnl': self.daily_pnl,
#             'daily_trades': self.daily_trades,
#             'consecutive_losses': self.consecutive_losses,
#             'max_drawdown': self.max_drawdown,
#             'risk_per_trade': self.config.RISK_PER_TRADE,
#             'max_daily_loss': self.config.MAX_DAILY_LOSS,
#             'max_positions': self.config.MAX_POSITIONS,
#             'current_balance': account_summary['balance']['current_balance'],
#             'initial_balance': account_summary['balance']['initial_balance'],
#             'balance_change_percent': account_summary['balance']['balance_change_percent'],
#             'loss_tracking': {
#                 'current_drawdown': self.max_drawdown,
#                 'consecutive_losses': self.consecutive_losses
#             }
#         }
    
#     def get_risk_summary(self):
#         """Get risk status summary (alias for backward compatibility)"""
#         return self.get_risk_metrics()
    
#     def _calculate_health_score(self):
#         """Calculate account health score (0-100)"""
#         score = 100
        
#         # Deduct for consecutive losses
#         score -= self.consecutive_losses * 10
        
#         # Deduct for drawdown
#         score -= self.max_drawdown * 100
        
#         # Deduct for daily loss
#         if self.initial_balance and self.daily_pnl < 0:
#             daily_loss_pct = abs(self.daily_pnl) / self.initial_balance
#             score -= daily_loss_pct * 50
        
#         return max(0, min(100, score))


# trading/managers/risk_manager.py
"""
Risk Manager - Updated for 3-Slot System with Fixed Lot Sizing
"""
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class RiskManager:
    """
    Manages risk for 3-slot fixed lot trading system
    """
    
    def __init__(self, account_manager, config):
        self.account_manager = account_manager
        self.config = config
        
        # Daily tracking
        self.daily_pnl = 0
        self.daily_trades = 0
        self.consecutive_losses = 0
        self.last_trade_pnl = 0
        self.last_reset_time = datetime.now()
        
        # Risk metrics
        self.max_drawdown = 0
        self.initial_balance = None
        
        logger.info("RiskManager initialized for 3-slot fixed lot system")
    
    # ============================================================================
    # INITIALIZATION
    # ============================================================================
    
    def update_initial_balance(self):
        """Update initial balance from account manager"""
        account_summary = self.account_manager.get_account_summary()
        if account_summary['balance']['initial_balance']:
            self.initial_balance = account_summary['balance']['initial_balance']
            logger.info(f"Initial balance set: ${self.initial_balance:.2f}")
    
    def reset_daily_stats(self):
        """Reset daily statistics"""
        now = datetime.now()
        if (now - self.last_reset_time).days >= 1:
            self.daily_pnl = 0
            self.daily_trades = 0
            self.consecutive_losses = 0
            self.last_reset_time = now
            logger.info("Daily risk statistics reset")
    
    # ============================================================================
    # POSITION SIZING (FIXED LOT SIZE)
    # ============================================================================
    
    def calculate_position_size(self, symbol, price, stop_loss_price):
        """
        Return fixed lot size from config
        No dynamic calculation - uses POSITION_SIZE_LOTS
        
        Args:
            symbol: Trading pair
            price: Entry price (not used for fixed sizing)
            stop_loss_price: Stop loss price (not used for fixed sizing)
            
        Returns:
            float: Fixed position size (lots)
        """
        # For fixed lot sizing, always return configured lot size
        if self.config.POSITION_SIZING == 'fixed_lots':
            position_size = self.config.POSITION_SIZE_LOTS
            logger.debug(f"Using fixed lot size for {symbol}: {position_size}")
            return position_size
        
        # Fallback to fixed lot size
        return self.config.POSITION_SIZE_LOTS
    
    def validate_position_size(self, symbol, quantity, price):
        """
        Validate position size meets minimum requirements
        
        Args:
            symbol: Trading pair
            quantity: Position size in lots
            price: Entry price
            
        Returns:
            bool: True if valid, False otherwise
        """
        # Check minimum position size in USDT
        position_value = quantity * price
        min_position_usdt = getattr(self.config, 'MIN_POSITION_SIZE_USDT', 10)
        
        if position_value < min_position_usdt:
            logger.warning(f"Position size ${position_value:.2f} below minimum ${min_position_usdt}")
            return False
        
        # Check maximum position size in USDT
        max_position_usdt = getattr(self.config, 'MAX_POSITION_SIZE_USDT', 10000)
        
        if position_value > max_position_usdt:
            logger.warning(f"Position size ${position_value:.2f} exceeds maximum ${max_position_usdt}")
            return False
        
        return True
    
    # ============================================================================
    # POSITION ENTRY CHECKS (3-SLOT SYSTEM)
    # ============================================================================
    
    def can_open_position(self, symbol):
        """
        Check if we can open a new position
        Considers 3-slot limits and risk parameters
        
        Args:
            symbol: Trading pair
            
        Returns:
            bool: True if can open, False otherwise
        """
        # Reset daily stats if new day
        self.reset_daily_stats()
        
        # Update initial balance if not set
        if self.initial_balance is None:
            self.update_initial_balance()
        
        # Check 1: Sufficient balance
        if not self.account_manager.can_trade():
            logger.warning("❌ Insufficient balance - cannot open position")
            return False
        
        # Check 2: Daily loss limit
        if self.initial_balance and self.daily_pnl <= -self.initial_balance * self.config.MAX_DAILY_LOSS:
            logger.warning(f"❌ Daily loss limit reached: ${abs(self.daily_pnl):.2f}")
            return False
        
        # Check 3: Maximum daily trades
        max_daily_trades = getattr(self.config, 'MAX_TRADES_PER_DAY', 50)
        if self.daily_trades >= max_daily_trades:
            logger.warning(f"❌ Maximum daily trades reached: {self.daily_trades}")
            return False
        
        # Check 4: Consecutive losses
        max_consecutive = getattr(self.config, 'MAX_LOSSES_IN_ROW', 5)
        if self.consecutive_losses >= max_consecutive:
            logger.warning(f"❌ Too many consecutive losses: {self.consecutive_losses}")
            return False
        
        # Check 5: Maximum drawdown
        if self.initial_balance:
            account_summary = self.account_manager.get_account_summary()
            current_equity = account_summary['equity']['total_equity']
            current_drawdown = (self.initial_balance - current_equity) / self.initial_balance
            
            if current_drawdown >= self.config.MAX_DRAWDOWN:
                logger.warning(f"❌ Maximum drawdown exceeded: {current_drawdown*100:.2f}%")
                return False
        
        # Check 6: Circuit breaker
        if self.config.ENABLE_CIRCUIT_BREAKER:
            if not self.account_manager.check_risk_limits():
                logger.warning("❌ Circuit breaker triggered - risk limits exceeded")
                return False
        
        logger.debug(f"✅ Risk checks passed for {symbol}")
        return True
    
    def check_slot_availability(self, position_manager, symbol):
        """
        Check if there's an available slot for new position
        
        Args:
            position_manager: PositionManager instance
            symbol: Trading pair
            
        Returns:
            bool: True if can open (existing position or slot available)
        """
        # Symbol already has position (can reverse) or slot available
        return position_manager.can_open_new_position(symbol)
    
    # ============================================================================
    # POSITION EXIT CHECKS (PERCENTAGE-BASED SL/TP)
    # ============================================================================
    
    def check_stop_loss(self, symbol, current_price, position):
        """
        Check if stop loss triggered (percentage-based)
        
        Args:
            symbol: Trading pair
            current_price: Current market price
            position: Position dict
            
        Returns:
            bool: True if should close, False otherwise
        """
        if position.get('stop_loss') is None:
            return False
        
        stop_loss = position['stop_loss']
        
        if position['side'] == 'BUY':
            # Long position: close if price <= SL
            if current_price <= stop_loss:
                loss_pct = ((current_price - position['entry_price']) / position['entry_price']) * 100
                logger.info(f"🛑 Stop loss hit: {symbol} @ ${current_price:.4f} ({loss_pct:.2f}%)")
                return True
        else:
            # Short position: close if price >= SL
            if current_price >= stop_loss:
                loss_pct = ((position['entry_price'] - current_price) / position['entry_price']) * 100
                logger.info(f"🛑 Stop loss hit: {symbol} @ ${current_price:.4f} ({loss_pct:.2f}%)")
                return True
        
        return False
    
    def check_take_profit(self, symbol, current_price, position):
        """
        Check if take profit triggered (percentage-based)
        
        Args:
            symbol: Trading pair
            current_price: Current market price
            position: Position dict
            
        Returns:
            bool: True if should close, False otherwise
        """
        if position.get('take_profit') is None:
            return False
        
        take_profit = position['take_profit']
        
        if position['side'] == 'BUY':
            # Long position: close if price >= TP
            if current_price >= take_profit:
                profit_pct = ((current_price - position['entry_price']) / position['entry_price']) * 100
                logger.info(f"🎯 Take profit hit: {symbol} @ ${current_price:.4f} (+{profit_pct:.2f}%)")
                return True
        else:
            # Short position: close if price <= TP
            if current_price <= take_profit:
                profit_pct = ((position['entry_price'] - current_price) / position['entry_price']) * 100
                logger.info(f"🎯 Take profit hit: {symbol} @ ${current_price:.4f} (+{profit_pct:.2f}%)")
                return True
        
        return False
    
    def check_trailing_stop(self, symbol, current_price, position):
        """
        Check trailing stop (disabled for reversal strategy by default)
        
        Args:
            symbol: Trading pair
            current_price: Current market price
            position: Position dict
            
        Returns:
            bool: True if should close, False otherwise
        """
        if not self.config.TRAILING_STOP_ENABLED:
            return False
        
        if position.get('trailing_stop') is None:
            return False
        
        trailing_distance = position['entry_price'] * (self.config.TRAILING_STOP_PERCENTAGE / 100)
        activation_threshold = position['entry_price'] * (self.config.TRAILING_STOP_ACTIVATION / 100)
        
        if position['side'] == 'BUY':
            # Long position
            profit = current_price - position['entry_price']
            
            if profit < activation_threshold:
                return False
            
            # Update trailing stop
            new_stop = current_price - trailing_distance
            
            if position.get('stop_loss') is None or new_stop > position['stop_loss']:
                position['stop_loss'] = new_stop
                logger.debug(f"Trailing stop updated: {symbol} → ${new_stop:.4f}")
            
            if current_price <= position['stop_loss']:
                logger.info(f"📉 Trailing stop triggered: {symbol} @ ${current_price:.4f}")
                return True
        
        else:  # SHORT
            # Short position
            profit = position['entry_price'] - current_price
            
            if profit < activation_threshold:
                return False
            
            # Update trailing stop
            new_stop = current_price + trailing_distance
            
            if position.get('stop_loss') is None or new_stop < position['stop_loss']:
                position['stop_loss'] = new_stop
                logger.debug(f"Trailing stop updated: {symbol} → ${new_stop:.4f}")
            
            if current_price >= position['stop_loss']:
                logger.info(f"📉 Trailing stop triggered: {symbol} @ ${current_price:.4f}")
                return True
        
        return False
    
    # ============================================================================
    # P&L TRACKING
    # ============================================================================
    
    def update_daily_pnl(self, pnl_change):
        """
        Update daily P&L and track statistics
        
        Args:
            pnl_change: P&L from closed trade
            
        Returns:
            bool: True if within limits, False if emergency stop needed
        """
        self.daily_pnl += pnl_change
        self.last_trade_pnl = pnl_change
        self.daily_trades += 1
        
        # Track consecutive losses
        if pnl_change < 0:
            self.consecutive_losses += 1
            logger.info(f"📉 Loss recorded: ${pnl_change:.2f} (Consecutive: {self.consecutive_losses})")
        else:
            logger.info(f"💰 Profit recorded: ${pnl_change:.2f}")
            self.consecutive_losses = 0
        
        # Update initial balance if not set
        if self.initial_balance is None:
            self.update_initial_balance()
        
        # Update drawdown
        if self.initial_balance:
            account_summary = self.account_manager.get_account_summary()
            current_equity = account_summary['equity']['total_equity']
            current_drawdown = (self.initial_balance - current_equity) / self.initial_balance
            self.max_drawdown = max(self.max_drawdown, current_drawdown)
            
            logger.info(f"📊 Daily P&L: ${self.daily_pnl:.2f} | "
                       f"Drawdown: {current_drawdown*100:.2f}% | "
                       f"Trades: {self.daily_trades}")
            
            # Check emergency conditions
            max_daily_loss_amount = self.initial_balance * self.config.MAX_DAILY_LOSS
            
            if self.daily_pnl <= -max_daily_loss_amount:
                logger.error(f"🚨 EMERGENCY: Daily loss limit exceeded!")
                logger.error(f"   Loss: ${abs(self.daily_pnl):.2f} / ${max_daily_loss_amount:.2f}")
                return False
            
            if current_drawdown >= self.config.MAX_DRAWDOWN:
                logger.error(f"🚨 EMERGENCY: Maximum drawdown exceeded!")
                logger.error(f"   Drawdown: {current_drawdown*100:.2f}% / {self.config.MAX_DRAWDOWN*100:.2f}%")
                return False
        
        return True
    
    def get_risk_status_for_new_trade(self):
        """
        Get risk status summary before opening new trade
        
        Returns:
            dict: Risk status information
        """
        return {
            'can_trade': self.can_open_position(''),
            'daily_pnl': self.daily_pnl,
            'daily_trades': self.daily_trades,
            'consecutive_losses': self.consecutive_losses,
            'max_drawdown': self.max_drawdown,
            'health_score': self._calculate_health_score()
        }
    
    # ============================================================================
    # REPORTING
    # ============================================================================
    
    def get_risk_metrics(self):
        """Get comprehensive risk metrics"""
        account_summary = self.account_manager.get_account_summary()
        
        # Calculate current drawdown
        current_drawdown = 0
        if self.initial_balance and self.initial_balance > 0:
            current_equity = account_summary['equity']['total_equity']
            current_drawdown = (self.initial_balance - current_equity) / self.initial_balance
        
        # Determine risk level
        risk_level = 'LOW'
        if self.consecutive_losses >= 3:
            risk_level = 'HIGH'
        elif self.consecutive_losses >= 2 or current_drawdown > 0.03:
            risk_level = 'MEDIUM'
        
        return {
            'risk_level': risk_level,
            'account_health_score': self._calculate_health_score(),
            
            # Daily metrics
            'daily_pnl': self.daily_pnl,
            'daily_trades': self.daily_trades,
            'consecutive_losses': self.consecutive_losses,
            
            # Drawdown tracking
            'current_drawdown': current_drawdown,
            'max_drawdown': self.max_drawdown,
            
            # Configuration
            'risk_per_trade': self.config.RISK_PER_TRADE,
            'max_daily_loss': self.config.MAX_DAILY_LOSS,
            'max_positions': self.config.MAX_POSITIONS,
            'position_size_lots': self.config.POSITION_SIZE_LOTS,
            'leverage': self.config.LEVERAGE,
            
            # Account status
            'current_balance': account_summary['balance']['current_balance'],
            'initial_balance': account_summary['balance']['initial_balance'],
            'balance_change_percent': account_summary['balance']['balance_change_percent'],
            
            # Loss tracking
            'loss_tracking': {
                'current_drawdown': current_drawdown,
                'max_drawdown': self.max_drawdown,
                'consecutive_losses': self.consecutive_losses,
                'last_trade_pnl': self.last_trade_pnl
            }
        }
    
    def get_risk_summary(self):
        """Alias for get_risk_metrics (backward compatibility)"""
        return self.get_risk_metrics()
    
    def _calculate_health_score(self):
        """
        Calculate account health score (0-100)
        Higher is better
        """
        score = 100
        
        # Deduct for consecutive losses (10 points each)
        score -= self.consecutive_losses * 10
        
        # Deduct for drawdown (100 points max)
        score -= self.max_drawdown * 100
        
        # Deduct for daily loss
        if self.initial_balance and self.initial_balance > 0 and self.daily_pnl < 0:
            daily_loss_pct = abs(self.daily_pnl) / self.initial_balance
            score -= daily_loss_pct * 50
        
        # Ensure score is between 0-100
        return max(0, min(100, score))
    
    def print_risk_status(self):
        """Print current risk status to console"""
        metrics = self.get_risk_metrics()
        
        print("\n" + "="*60)
        print("RISK STATUS")
        print("="*60)
        print(f"Risk Level: {metrics['risk_level']}")
        print(f"Health Score: {metrics['account_health_score']:.1f}/100")
        print(f"Daily P&L: ${metrics['daily_pnl']:.2f}")
        print(f"Daily Trades: {metrics['daily_trades']}")
        print(f"Consecutive Losses: {metrics['consecutive_losses']}")
        print(f"Current Drawdown: {metrics['current_drawdown']*100:.2f}%")
        print(f"Max Drawdown: {metrics['max_drawdown']*100:.2f}%")
        print("="*60 + "\n")