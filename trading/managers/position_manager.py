# # trading/position_manager.py
# """
# Unified Position Manager - Tracks real-time positions from exchange
# Merges: position_tracker.py + position_manager.py
# """
# import logging
# import threading
# import time
# from datetime import datetime
# from typing import Dict, List, Optional

# from app_config import AppConfig

# logger = logging.getLogger(__name__)


# class PositionManager:
#     """
#     Unified position management - syncs with exchange and tracks P&L
#     Single source of truth for all positions
#     """
    
#     def __init__(self, client, use_futures=None):
#         self.client = client
#         self.use_futures = use_futures if use_futures is not None else AppConfig.USE_FUTURES
        
#         # Position data - single source of truth
#         self.positions = {}  # symbol -> position_data
#         self.closed_positions = []  # History of closed positions
#         self.last_update = None
        
#         # Threading for auto-updates
#         self.update_thread = None
#         self.running = False
#         self.shutdown_event = None
        
#         logger.info(f"PositionManager initialized for {self._get_market_type()}")
    
#     def _get_market_type(self):
#         """Get market type name"""
#         return "FUTURES" if self.use_futures else "SPOT"
    
#     # ============================================================================
#     # INITIALIZATION & SYNC
#     # ============================================================================
    
#     def initialize(self):
#         """Initialize positions from exchange - called once at startup"""
#         try:
#             if self.use_futures:
#                 return self._initialize_futures_positions()
#             else:
#                 return self._initialize_spot_positions()
#         except Exception as e:
#             logger.error(f"Error initializing positions: {e}")
#             return False
    
#     def _initialize_futures_positions(self):
#         """Initialize futures positions"""
#         positions_data = self.client.futures_position_information()
#         count = 0
        
#         for pos in positions_data:
#             symbol = pos['symbol']
#             position_amt = float(pos['positionAmt'])
            
#             if abs(position_amt) > 0:
#                 self.positions[symbol] = {
#                     'symbol': symbol,
#                     'side': 'BUY' if position_amt > 0 else 'SELL',
#                     'quantity': abs(position_amt),
#                     'entry_price': float(pos['entryPrice']),
#                     'current_price': float(pos['markPrice']),
#                     'unrealized_pnl': float(pos['unRealizedProfit']),
#                     'stop_loss': None,
#                     'take_profit': None,
#                     'trailing_stop': None,
#                     'status': 'open',
#                     'open_time': datetime.now(),
#                     'updated_at': datetime.now()
#                 }
#                 count += 1
#                 logger.info(f"Loaded position: {symbol} {self.positions[symbol]['side']} "
#                           f"{self.positions[symbol]['quantity']} @ {self.positions[symbol]['entry_price']}")
        
#         self.last_update = datetime.now()
#         logger.info(f"Initialized {count} futures positions")
#         return True
    
#     def _initialize_spot_positions(self):
#         """Initialize spot positions from balances"""
#         account_info = self.client.get_account()
#         count = 0
        
#         for balance in account_info['balances']:
#             asset = balance['asset']
#             total = float(balance['free']) + float(balance['locked'])
            
#             if asset != 'USDT' and total > 0:
#                 symbol = f"{asset}USDT"
#                 try:
#                     ticker = self.client.get_symbol_ticker(symbol=symbol)
#                     current_price = float(ticker['price'])
                    
#                     self.positions[symbol] = {
#                         'symbol': symbol,
#                         'side': 'BUY',
#                         'quantity': total,
#                         'entry_price': current_price,  # Unknown for existing positions
#                         'current_price': current_price,
#                         'unrealized_pnl': 0,  # Can't calculate without entry price
#                         'stop_loss': None,
#                         'take_profit': None,
#                         'trailing_stop': None,
#                         'status': 'open',
#                         'open_time': datetime.now(),
#                         'updated_at': datetime.now()
#                     }
#                     count += 1
#                     logger.info(f"Loaded spot position: {symbol} {total}")
#                 except Exception as e:
#                     logger.warning(f"Could not load position for {symbol}: {e}")
        
#         self.last_update = datetime.now()
#         logger.info(f"Initialized {count} spot positions")
#         return True
    
#     # ============================================================================
#     # POSITION UPDATES (Real-time sync with exchange)
#     # ============================================================================
    
#     def update_positions(self):
#         """Update all positions from exchange"""
#         try:
#             if self.use_futures:
#                 return self._update_futures_positions()
#             else:
#                 return self._update_spot_positions()
#         except Exception as e:
#             logger.error(f"Error updating positions: {e}")
#             return False
    
#     def _update_futures_positions(self):
#         """Update futures positions"""
#         positions_data = self.client.futures_position_information()
#         current_symbols = set()
        
#         for pos in positions_data:
#             symbol = pos['symbol']
#             position_amt = float(pos['positionAmt'])
#             current_symbols.add(symbol)
            
#             if abs(position_amt) > 0:
#                 mark_price = float(pos['markPrice'])
#                 unrealized_pnl = float(pos['unRealizedProfit'])
                
#                 if symbol in self.positions:
#                     # Update existing position
#                     self.positions[symbol]['current_price'] = mark_price
#                     self.positions[symbol]['unrealized_pnl'] = unrealized_pnl
#                     self.positions[symbol]['updated_at'] = datetime.now()
#                 else:
#                     # New position detected (opened externally or by another process)
#                     self.positions[symbol] = {
#                         'symbol': symbol,
#                         'side': 'BUY' if position_amt > 0 else 'SELL',
#                         'quantity': abs(position_amt),
#                         'entry_price': float(pos['entryPrice']),
#                         'current_price': mark_price,
#                         'unrealized_pnl': unrealized_pnl,
#                         'stop_loss': None,
#                         'take_profit': None,
#                         'trailing_stop': None,
#                         'status': 'open',
#                         'open_time': datetime.now(),
#                         'updated_at': datetime.now()
#                     }
#                     logger.info(f"New external position detected: {symbol}")
#             else:
#                 # Position closed
#                 if symbol in self.positions:
#                     self._close_position_internal(symbol, mark_price, 'exchange_closed')
        
#         # Check for positions closed externally
#         for symbol in list(self.positions.keys()):
#             if symbol not in current_symbols or self.positions[symbol]['status'] == 'closed':
#                 continue
#             # Position exists locally but not on exchange
#             try:
#                 ticker = self.client.get_symbol_ticker(symbol=symbol)
#                 final_price = float(ticker['price'])
#                 self._close_position_internal(symbol, final_price, 'external_close')
#             except:
#                 pass
        
#         self.last_update = datetime.now()
#         return True
    
#     def _update_spot_positions(self):
#         """Update spot positions (prices only, positions tracked internally)"""
#         for symbol in list(self.positions.keys()):
#             try:
#                 ticker = self.client.get_symbol_ticker(symbol=symbol)
#                 current_price = float(ticker['price'])
                
#                 if symbol in self.positions:
#                     self.positions[symbol]['current_price'] = current_price
#                     self.positions[symbol]['updated_at'] = datetime.now()
                    
#                     # Calculate unrealized P&L if we have entry price
#                     if self.positions[symbol]['entry_price'] > 0:
#                         qty = self.positions[symbol]['quantity']
#                         entry = self.positions[symbol]['entry_price']
#                         self.positions[symbol]['unrealized_pnl'] = (current_price - entry) * qty
#             except Exception as e:
#                 logger.warning(f"Error updating {symbol}: {e}")
        
#         self.last_update = datetime.now()
#         return True
    
#     # ============================================================================
#     # POSITION MANAGEMENT (Open/Close)
#     # ============================================================================
    
#     def open_position(self, symbol, side, quantity, entry_price):
#         """
#         Open a new position (called by trade executor after order fills)
#         """
#         if symbol in self.positions and self.positions[symbol]['status'] == 'open':
#             logger.warning(f"Position already exists for {symbol}")
#             return False
        
#         self.positions[symbol] = {
#             'symbol': symbol,
#             'side': side,
#             'quantity': quantity,
#             'entry_price': entry_price,
#             'current_price': entry_price,
#             'unrealized_pnl': 0.0,
#             'stop_loss': None,
#             'take_profit': None,
#             'trailing_stop': None,
#             'status': 'open',
#             'open_time': datetime.now(),
#             'updated_at': datetime.now()
#         }
        
#         logger.info(f"Position opened: {symbol} {side} {quantity} @ {entry_price}")
#         return True
    
#     def close_position(self, symbol, close_price, reason='manual'):
#         """
#         Close a position (called by trade executor after order fills)
#         Returns realized P&L
#         """
#         if symbol not in self.positions:
#             logger.warning(f"No position to close for {symbol}")
#             return None
        
#         return self._close_position_internal(symbol, close_price, reason)
    
#     def _close_position_internal(self, symbol, close_price, reason):
#         """Internal method to close position and calculate P&L"""
#         position = self.positions[symbol]
        
#         # Calculate realized P&L
#         if position['side'] == 'BUY':
#             realized_pnl = (close_price - position['entry_price']) * position['quantity']
#         else:
#             realized_pnl = (position['entry_price'] - close_price) * position['quantity']
        
#         # Create closed position record
#         closed_position = position.copy()
#         closed_position.update({
#             'close_price': close_price,
#             'close_time': datetime.now(),
#             'close_reason': reason,
#             'realized_pnl': realized_pnl,
#             'status': 'closed'
#         })
        
#         # Add to history
#         self.closed_positions.append(closed_position)
        
#         # Remove from active positions
#         del self.positions[symbol]
        
#         logger.info(f"Position closed: {symbol} @ {close_price} | "
#                    f"P&L: {realized_pnl:.2f} | Reason: {reason}")
        
#         return realized_pnl
    
#     def update_stop_levels(self, symbol, stop_loss=None, take_profit=None, trailing_stop=None):
#         """Update stop loss, take profit, or trailing stop"""
#         if symbol not in self.positions:
#             return False
        
#         if stop_loss is not None:
#             self.positions[symbol]['stop_loss'] = stop_loss
#         if take_profit is not None:
#             self.positions[symbol]['take_profit'] = take_profit
#         if trailing_stop is not None:
#             self.positions[symbol]['trailing_stop'] = trailing_stop
        
#         logger.debug(f"Updated stops for {symbol}: SL={stop_loss}, TP={take_profit}")
#         return True
    
#     # ============================================================================
#     # AUTO-UPDATE THREAD
#     # ============================================================================
    
#     def start_auto_updates(self, interval=5):
#         """Start automatic position updates"""
#         if self.running:
#             logger.warning("Auto-updates already running")
#             return
        
#         self.running = True
#         self.shutdown_event = threading.Event()
        
#         def update_loop():
#             while self.running and not self.shutdown_event.is_set():
#                 try:
#                     self.update_positions()
#                     self.shutdown_event.wait(interval)
#                 except Exception as e:
#                     logger.error(f"Error in position update loop: {e}")
#                     time.sleep(5)
            
#             logger.info("Position auto-update stopped")
        
#         self.update_thread = threading.Thread(target=update_loop, daemon=True)
#         self.update_thread.start()
        
#         logger.info(f"Position auto-updates started (interval: {interval}s)")
    
#     def stop_auto_updates(self):
#         """Stop automatic position updates"""
#         if not self.running:
#             return
        
#         self.running = False
#         if self.shutdown_event:
#             self.shutdown_event.set()
        
#         if self.update_thread and self.update_thread.is_alive():
#             self.update_thread.join(timeout=5)
        
#         logger.info("Position auto-updates stopped")
    
#     # ============================================================================
#     # GETTERS & QUERIES
#     # ============================================================================
    
#     def get_position(self, symbol):
#         """Get position for a specific symbol"""
#         return self.positions.get(symbol)
    
#     def get_all_positions(self):
#         """Get all active positions"""
#         return self.positions.copy()
    
#     def has_position(self, symbol):
#         """Check if position exists for symbol"""
#         return symbol in self.positions and self.positions[symbol]['status'] == 'open'
    
#     def get_position_count(self):
#         """Get number of open positions"""
#         return len(self.positions)
    
#     def get_total_unrealized_pnl(self):
#         """Get total unrealized P&L across all positions"""
#         return sum(pos['unrealized_pnl'] for pos in self.positions.values())
    
#     def get_closed_positions(self, limit=None):
#         """Get closed position history"""
#         if limit:
#             return self.closed_positions[-limit:]
#         return self.closed_positions.copy()
    
#     def get_total_realized_pnl(self):
#         """Get total realized P&L from all closed positions"""
#         return sum(pos['realized_pnl'] for pos in self.closed_positions)
    
#     def get_position_summary(self):
#         """Get comprehensive position summary"""
#         long_positions = [p for p in self.positions.values() if p['side'] == 'BUY']
#         short_positions = [p for p in self.positions.values() if p['side'] == 'SELL']
        
#         return {
#             'total_positions': len(self.positions),
#             'long_positions': len(long_positions),
#             'short_positions': len(short_positions),
#             'total_unrealized_pnl': self.get_total_unrealized_pnl(),
#             'total_realized_pnl': self.get_total_realized_pnl(),
#             'last_update': self.last_update.isoformat() if self.last_update else None,
#             'positions': list(self.positions.values())
#         }
    
#     def cleanup(self):
#         """Cleanup resources"""
#         self.stop_auto_updates()
#         logger.info("PositionManager cleanup complete")


# trading/managers/position_manager.py
"""
3-Slot Position Manager with Signal Reversal Support
Tracks positions from exchange + manages 3-slot allocation
"""
import logging
import threading
import time
from datetime import datetime
from typing import Dict, List, Optional

from app_config import AppConfig

logger = logging.getLogger(__name__)


class PositionManager:
    """
    3-Slot Position Manager with Signal Reversal Strategy
    """
    
    def __init__(self, client, use_futures=None):
        self.client = client
        self.use_futures = use_futures if use_futures is not None else AppConfig.USE_FUTURES
        
        # ============================================================================
        # 3-SLOT SYSTEM
        # ============================================================================
        
        # Position slots - maximum 3 concurrent positions
        self.slots = {
            'slot_1': None,
            'slot_2': None,
            'slot_3': None
        }
        
        # Symbol to slot mapping - tracks which symbol occupies which slot
        self.symbol_to_slot = {}  # symbol -> slot_name
        
        # Position data from exchange
        self.positions = {}  # symbol -> position_data (synced with slots)
        self.closed_positions = []  # History
        self.last_update = None
        
        # Threading
        self.update_thread = None
        self.running = False
        self.shutdown_event = None
        
        logger.info(f"PositionManager initialized - 3-Slot System for {self._get_market_type()}")
    
    def _get_market_type(self):
        return "FUTURES" if self.use_futures else "SPOT"
    
    # ============================================================================
    # 3-SLOT MANAGEMENT
    # ============================================================================
    
    def get_available_slot(self) -> Optional[str]:
        """Find first available slot"""
        for slot_name, position in self.slots.items():
            if position is None:
                return slot_name
        return None
    
    def get_slot_count_used(self) -> int:
        """Get number of slots currently in use"""
        return sum(1 for slot in self.slots.values() if slot is not None)
    
    def can_open_new_position(self, symbol: str) -> bool:
        """
        Check if we can open a position for this symbol
        Returns True if:
        - Symbol already has a position (for reversal)
        - Or there's an available slot
        """
        # If symbol already has position, we can reverse it
        if symbol in self.symbol_to_slot:
            logger.debug(f"{symbol} already has position - reversal allowed")
            return True
        
        # Check if there's an available slot
        available_slot = self.get_available_slot()
        if available_slot:
            logger.debug(f"Slot {available_slot} available for {symbol}")
            return True
        
        logger.warning(f"All 3 slots occupied - cannot open position for {symbol}")
        return False
    
    def assign_symbol_to_slot(self, symbol: str) -> Optional[str]:
        """
        Assign symbol to a slot
        Returns slot_name or None if no slots available
        """
        # If symbol already assigned, return existing slot
        if symbol in self.symbol_to_slot:
            return self.symbol_to_slot[symbol]
        
        # Find available slot
        slot_name = self.get_available_slot()
        if slot_name:
            self.symbol_to_slot[symbol] = slot_name
            logger.info(f"Assigned {symbol} to {slot_name}")
            return slot_name
        
        return None
    
    def release_symbol_slot(self, symbol: str):
        """Release slot when position closes"""
        if symbol in self.symbol_to_slot:
            slot_name = self.symbol_to_slot[symbol]
            self.slots[slot_name] = None
            del self.symbol_to_slot[symbol]
            logger.info(f"Released {slot_name} (was {symbol})")
    
    def get_slot_summary(self) -> Dict:
        """Get summary of slot allocation"""
        return {
            'slot_1': self.slots['slot_1']['symbol'] if self.slots['slot_1'] else 'Empty',
            'slot_2': self.slots['slot_2']['symbol'] if self.slots['slot_2'] else 'Empty',
            'slot_3': self.slots['slot_3']['symbol'] if self.slots['slot_3'] else 'Empty',
            'occupied_slots': self.get_slot_count_used(),
            'available_slots': 3 - self.get_slot_count_used()
        }
    
    # ============================================================================
    # INITIALIZATION
    # ============================================================================
    
    def initialize(self):
        """Initialize positions from exchange"""
        try:
            if self.use_futures:
                return self._initialize_futures_positions()
            else:
                return self._initialize_spot_positions()
        except Exception as e:
            logger.error(f"Error initializing positions: {e}")
            return False
    
    def _initialize_futures_positions(self):
        """Initialize futures positions and assign to slots"""
        positions_data = self.client.futures_position_information()
        count = 0
        
        for pos in positions_data:
            symbol = pos['symbol']
            position_amt = float(pos['positionAmt'])
            
            if abs(position_amt) > 0:
                # Assign to slot
                slot_name = self.assign_symbol_to_slot(symbol)
                if not slot_name:
                    logger.warning(f"No slot available for existing position {symbol}")
                    continue
                
                position_data = {
                    'symbol': symbol,
                    'side': 'BUY' if position_amt > 0 else 'SELL',
                    'quantity': abs(position_amt),
                    'entry_price': float(pos['entryPrice']),
                    'current_price': float(pos['markPrice']),
                    'unrealized_pnl': float(pos['unRealizedProfit']),
                    'stop_loss': None,
                    'take_profit': None,
                    'trailing_stop': None,
                    'status': 'open',
                    'open_time': datetime.now(),
                    'updated_at': datetime.now(),
                    'slot': slot_name
                }
                
                self.positions[symbol] = position_data
                self.slots[slot_name] = position_data
                count += 1
                
                logger.info(f"Loaded position: {symbol} {position_data['side']} "
                          f"{position_data['quantity']} @ {position_data['entry_price']} "
                          f"(Slot: {slot_name})")
        
        self.last_update = datetime.now()
        logger.info(f"Initialized {count} futures positions across {count} slots")
        logger.info(f"Slot status: {self.get_slot_summary()}")
        return True
    
    def _initialize_spot_positions(self):
        """Initialize spot positions (similar to futures)"""
        account_info = self.client.get_account()
        count = 0
        
        for balance in account_info['balances']:
            asset = balance['asset']
            total = float(balance['free']) + float(balance['locked'])
            
            if asset != 'USDT' and total > 0:
                symbol = f"{asset}USDT"
                
                # Assign to slot
                slot_name = self.assign_symbol_to_slot(symbol)
                if not slot_name:
                    logger.warning(f"No slot available for {symbol}")
                    continue
                
                try:
                    ticker = self.client.get_symbol_ticker(symbol=symbol)
                    current_price = float(ticker['price'])
                    
                    position_data = {
                        'symbol': symbol,
                        'side': 'BUY',
                        'quantity': total,
                        'entry_price': current_price,
                        'current_price': current_price,
                        'unrealized_pnl': 0,
                        'stop_loss': None,
                        'take_profit': None,
                        'trailing_stop': None,
                        'status': 'open',
                        'open_time': datetime.now(),
                        'updated_at': datetime.now(),
                        'slot': slot_name
                    }
                    
                    self.positions[symbol] = position_data
                    self.slots[slot_name] = position_data
                    count += 1
                    
                    logger.info(f"Loaded spot position: {symbol} {total} (Slot: {slot_name})")
                except Exception as e:
                    logger.warning(f"Could not load position for {symbol}: {e}")
        
        self.last_update = datetime.now()
        logger.info(f"Initialized {count} spot positions")
        return True
    
    # ============================================================================
    # POSITION MANAGEMENT
    # ============================================================================
    
    def open_position(self, symbol, side, quantity, entry_price):
        """
        Open a new position
        Called by trade executor after order fills
        """
        # Assign to slot
        slot_name = self.assign_symbol_to_slot(symbol)
        if not slot_name:
            logger.error(f"Cannot open position - no slot available for {symbol}")
            return False
        
        position_data = {
            'symbol': symbol,
            'side': side,
            'quantity': quantity,
            'entry_price': entry_price,
            'current_price': entry_price,
            'unrealized_pnl': 0.0,
            'stop_loss': None,
            'take_profit': None,
            'trailing_stop': None,
            'status': 'open',
            'open_time': datetime.now(),
            'updated_at': datetime.now(),
            'slot': slot_name
        }
        
        self.positions[symbol] = position_data
        self.slots[slot_name] = position_data
        
        logger.info(f"✅ Position opened: {symbol} {side} {quantity} @ {entry_price} "
                   f"(Slot: {slot_name})")
        logger.info(f"Slot status: {self.get_slot_summary()}")
        return True
    
    def close_position(self, symbol, close_price, reason='manual'):
        """
        Close a position
        Returns realized P&L
        """
        if symbol not in self.positions:
            logger.warning(f"No position to close for {symbol}")
            return None
        
        position = self.positions[symbol]
        
        # Calculate realized P&L
        if position['side'] == 'BUY':
            realized_pnl = (close_price - position['entry_price']) * position['quantity']
        else:
            realized_pnl = (position['entry_price'] - close_price) * position['quantity']
        
        # Create closed position record
        closed_position = position.copy()
        closed_position.update({
            'close_price': close_price,
            'close_time': datetime.now(),
            'close_reason': reason,
            'realized_pnl': realized_pnl,
            'status': 'closed'
        })
        
        # Add to history
        self.closed_positions.append(closed_position)
        
        # Release slot
        self.release_symbol_slot(symbol)
        
        # Remove from positions
        del self.positions[symbol]
        
        logger.info(f"✅ Position closed: {symbol} @ {close_price} | "
                   f"P&L: {realized_pnl:.2f} | Reason: {reason}")
        logger.info(f"Slot status: {self.get_slot_summary()}")
        
        return realized_pnl
    
    def update_stop_levels(self, symbol, stop_loss=None, take_profit=None, trailing_stop=None):
        """Update stop loss, take profit, or trailing stop"""
        if symbol not in self.positions:
            return False
        
        if stop_loss is not None:
            self.positions[symbol]['stop_loss'] = stop_loss
        if take_profit is not None:
            self.positions[symbol]['take_profit'] = take_profit
        if trailing_stop is not None:
            self.positions[symbol]['trailing_stop'] = trailing_stop
        
        logger.debug(f"Updated stops for {symbol}: SL={stop_loss}, TP={take_profit}")
        return True
    
    def update_position_pnl(self, symbol, current_price):
        """Update unrealized P&L for a position"""
        if symbol not in self.positions:
            return
        
        position = self.positions[symbol]
        position['current_price'] = current_price
        
        if position['side'] == 'BUY':
            position['unrealized_pnl'] = (current_price - position['entry_price']) * position['quantity']
        else:
            position['unrealized_pnl'] = (position['entry_price'] - current_price) * position['quantity']
        
        position['updated_at'] = datetime.now()
        
        # Update slot reference
        if symbol in self.symbol_to_slot:
            slot_name = self.symbol_to_slot[symbol]
            self.slots[slot_name] = position
    
    # ============================================================================
    # POSITION UPDATES (Exchange Sync)
    # ============================================================================
    
    def update_positions(self):
        """Update all positions from exchange"""
        try:
            if self.use_futures:
                return self._update_futures_positions()
            else:
                return self._update_spot_positions()
        except Exception as e:
            logger.error(f"Error updating positions: {e}")
            return False
    
    def _update_futures_positions(self):
        """Update futures positions from exchange"""
        positions_data = self.client.futures_position_information()
        
        for pos in positions_data:
            symbol = pos['symbol']
            position_amt = float(pos['positionAmt'])
            
            if abs(position_amt) > 0 and symbol in self.positions:
                mark_price = float(pos['markPrice'])
                self.update_position_pnl(symbol, mark_price)
        
        self.last_update = datetime.now()
        return True
    
    def _update_spot_positions(self):
        """Update spot positions"""
        for symbol in list(self.positions.keys()):
            try:
                ticker = self.client.get_symbol_ticker(symbol=symbol)
                current_price = float(ticker['price'])
                self.update_position_pnl(symbol, current_price)
            except Exception as e:
                logger.warning(f"Error updating {symbol}: {e}")
        
        self.last_update = datetime.now()
        return True
    
    # ============================================================================
    # AUTO-UPDATE THREAD
    # ============================================================================
    
    def start_auto_updates(self, interval=5):
        """Start automatic position updates"""
        if self.running:
            return
        
        self.running = True
        self.shutdown_event = threading.Event()
        
        def update_loop():
            while self.running and not self.shutdown_event.is_set():
                try:
                    self.update_positions()
                    self.shutdown_event.wait(interval)
                except Exception as e:
                    logger.error(f"Error in position update loop: {e}")
                    time.sleep(5)
        
        self.update_thread = threading.Thread(target=update_loop, daemon=True)
        self.update_thread.start()
        logger.info(f"Position auto-updates started (interval: {interval}s)")
    
    def stop_auto_updates(self):
        """Stop automatic position updates"""
        if not self.running:
            return
        
        self.running = False
        if self.shutdown_event:
            self.shutdown_event.set()
        
        if self.update_thread and self.update_thread.is_alive():
            self.update_thread.join(timeout=5)
        
        logger.info("Position auto-updates stopped")
    
    # ============================================================================
    # GETTERS & QUERIES
    # ============================================================================
    
    def get_position(self, symbol):
        """Get position for a specific symbol"""
        return self.positions.get(symbol)
    
    def get_all_positions(self):
        """Get all active positions"""
        return self.positions.copy()
    
    def has_position(self, symbol):
        """Check if position exists for symbol"""
        return symbol in self.positions
    
    def get_position_count(self):
        """Get number of open positions"""
        return len(self.positions)
    
    def get_total_unrealized_pnl(self):
        """Get total unrealized P&L"""
        return sum(pos['unrealized_pnl'] for pos in self.positions.values())
    
    def get_closed_positions(self, limit=None):
        """Get closed position history"""
        if limit:
            return self.closed_positions[-limit:]
        return self.closed_positions.copy()
    
    def get_total_realized_pnl(self):
        """Get total realized P&L"""
        return sum(pos['realized_pnl'] for pos in self.closed_positions)
    
    def get_position_summary(self):
        """Get comprehensive position summary"""
        long_positions = [p for p in self.positions.values() if p['side'] == 'BUY']
        short_positions = [p for p in self.positions.values() if p['side'] == 'SELL']
        
        return {
            'total_positions': len(self.positions),
            'long_positions': len(long_positions),
            'short_positions': len(short_positions),
            'total_unrealized_pnl': self.get_total_unrealized_pnl(),
            'total_realized_pnl': self.get_total_realized_pnl(),
            'slot_allocation': self.get_slot_summary(),
            'last_update': self.last_update.isoformat() if self.last_update else None,
            'positions': list(self.positions.values())
        }
    
    def cleanup(self):
        """Cleanup resources"""
        self.stop_auto_updates()
        logger.info("PositionManager cleanup complete")