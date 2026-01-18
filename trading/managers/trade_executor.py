# # trading/trade_executor.py
# """
# Trade Executor - Handles order placement and execution
# Updated to use unified PositionManager
# """
# import logging
# from binance.exceptions import BinanceAPIException
# from datetime import datetime

# from app_config import AppConfig

# logger = logging.getLogger(__name__)


# class TradeExecutor:
#     """
#     Executes trades on Binance exchange
#     """
    
#     def __init__(self, client, order_manager, position_manager, config):
#         self.client = client
#         self.order_manager = order_manager
#         self.position_manager = position_manager
#         self.config = config
        
#         # Use config for market type
#         self.use_futures = config.USE_FUTURES
        
#         logger.info(f"TradeExecutor initialized for {self._get_market_type()}")
    
#     def _get_market_type(self):
#         """Get market type name"""
#         return "FUTURES" if self.use_futures else "SPOT"
    
#     # ============================================================================
#     # ORDER PLACEMENT
#     # ============================================================================
    
#     def place_market_order(self, symbol, side, quantity):
#         """
#         Place a market order
        
#         Args:
#             symbol: Trading pair (e.g., 'BTCUSDT')
#             side: 'BUY' or 'SELL'
#             quantity: Order quantity
            
#         Returns:
#             dict: {'success': bool, 'order_id': str, 'executed_price': float, ...}
#         """
#         try:
#             logger.info(f"Placing MARKET {side} order: {symbol} {quantity}")
            
#             if self.use_futures:
#                 order = self.client.futures_create_order(
#                     symbol=symbol,
#                     side=side,
#                     type='MARKET',
#                     quantity=quantity
#                 )
#             else:
#                 order = self.client.create_order(
#                     symbol=symbol,
#                     side=side,
#                     type='MARKET',
#                     quantity=quantity
#                 )
            
#             # Extract order details
#             order_id = order['orderId']
#             executed_qty = float(order.get('executedQty', quantity))
            
#             # Get executed price
#             if 'avgPrice' in order and order['avgPrice']:
#                 executed_price = float(order['avgPrice'])
#             elif 'fills' in order and order['fills']:
#                 # Calculate average from fills
#                 total_value = sum(float(fill['price']) * float(fill['qty']) for fill in order['fills'])
#                 total_qty = sum(float(fill['qty']) for fill in order['fills'])
#                 executed_price = total_value / total_qty if total_qty > 0 else 0
#             else:
#                 # Fallback to current price
#                 executed_price = self.get_current_price(symbol) or 0
            
#             logger.info(f"✅ Market order executed: {order_id} | {executed_qty} @ {executed_price}")
            
#             return {
#                 'success': True,
#                 'order_id': order_id,
#                 'status': order.get('status', 'FILLED'),
#                 'executed_qty': executed_qty,
#                 'executed_price': executed_price,
#                 'order': order
#             }
            
#         except BinanceAPIException as e:
#             logger.error(f"❌ Binance API error placing market order: {e.message}")
#             return {
#                 'success': False,
#                 'error': str(e.message),
#                 'error_code': e.code
#             }
#         except Exception as e:
#             logger.error(f"❌ Error placing market order: {e}")
#             return {
#                 'success': False,
#                 'error': str(e)
#             }
    
#     def place_limit_order(self, symbol, side, quantity, price):
#         """
#         Place a limit order
        
#         Args:
#             symbol: Trading pair
#             side: 'BUY' or 'SELL'
#             quantity: Order quantity
#             price: Limit price
            
#         Returns:
#             dict: Order result
#         """
#         try:
#             logger.info(f"Placing LIMIT {side} order: {symbol} {quantity} @ {price}")
            
#             if self.use_futures:
#                 order = self.client.futures_create_order(
#                     symbol=symbol,
#                     side=side,
#                     type='LIMIT',
#                     quantity=quantity,
#                     price=price,
#                     timeInForce='GTC'  # Good Till Cancel
#                 )
#             else:
#                 order = self.client.create_order(
#                     symbol=symbol,
#                     side=side,
#                     type='LIMIT',
#                     quantity=quantity,
#                     price=price,
#                     timeInForce='GTC'
#                 )
            
#             order_id = order['orderId']
#             logger.info(f"✅ Limit order placed: {order_id}")
            
#             return {
#                 'success': True,
#                 'order_id': order_id,
#                 'status': order.get('status', 'NEW'),
#                 'price': price,
#                 'order': order
#             }
            
#         except BinanceAPIException as e:
#             logger.error(f"❌ Binance API error placing limit order: {e.message}")
#             return {
#                 'success': False,
#                 'error': str(e.message),
#                 'error_code': e.code
#             }
#         except Exception as e:
#             logger.error(f"❌ Error placing limit order: {e}")
#             return {
#                 'success': False,
#                 'error': str(e)
#             }
    
#     def place_stop_market_order(self, symbol, side, quantity, stop_price):
#         """
#         Place a stop market order (stop loss)
        
#         Args:
#             symbol: Trading pair
#             side: 'BUY' or 'SELL'
#             quantity: Order quantity
#             stop_price: Stop trigger price
            
#         Returns:
#             dict: Order result
#         """
#         try:
#             logger.info(f"Placing STOP_MARKET {side} order: {symbol} {quantity} @ stop {stop_price}")
            
#             if self.use_futures:
#                 order = self.client.futures_create_order(
#                     symbol=symbol,
#                     side=side,
#                     type='STOP_MARKET',
#                     quantity=quantity,
#                     stopPrice=stop_price
#                 )
#             else:
#                 order = self.client.create_order(
#                     symbol=symbol,
#                     side=side,
#                     type='STOP_LOSS',
#                     quantity=quantity,
#                     stopPrice=stop_price
#                 )
            
#             order_id = order['orderId']
#             logger.info(f"✅ Stop market order placed: {order_id}")
            
#             return {
#                 'success': True,
#                 'order_id': order_id,
#                 'status': order.get('status', 'NEW'),
#                 'stop_price': stop_price,
#                 'order': order
#             }
            
#         except BinanceAPIException as e:
#             logger.error(f"❌ Binance API error placing stop order: {e.message}")
#             return {
#                 'success': False,
#                 'error': str(e.message),
#                 'error_code': e.code
#             }
#         except Exception as e:
#             logger.error(f"❌ Error placing stop order: {e}")
#             return {
#                 'success': False,
#                 'error': str(e)
#             }
    
#     # ============================================================================
#     # ORDER MANAGEMENT
#     # ============================================================================
    
#     def cancel_order(self, symbol, order_id):
#         """Cancel an existing order"""
#         try:
#             logger.info(f"Cancelling order {order_id} for {symbol}")
            
#             if self.use_futures:
#                 result = self.client.futures_cancel_order(
#                     symbol=symbol,
#                     orderId=order_id
#                 )
#             else:
#                 result = self.client.cancel_order(
#                     symbol=symbol,
#                     orderId=order_id
#                 )
            
#             logger.info(f"✅ Order cancelled: {order_id}")
            
#             return {
#                 'success': True,
#                 'order_id': order_id,
#                 'result': result
#             }
            
#         except BinanceAPIException as e:
#             logger.error(f"❌ Binance API error cancelling order: {e.message}")
#             return {
#                 'success': False,
#                 'error': str(e.message),
#                 'error_code': e.code
#             }
#         except Exception as e:
#             logger.error(f"❌ Error cancelling order: {e}")
#             return {
#                 'success': False,
#                 'error': str(e)
#             }
    
#     def cancel_all_orders(self, symbol):
#         """Cancel all open orders for a symbol"""
#         try:
#             logger.info(f"Cancelling all orders for {symbol}")
            
#             if self.use_futures:
#                 result = self.client.futures_cancel_all_open_orders(symbol=symbol)
#             else:
#                 result = self.client.cancel_open_orders(symbol=symbol)
            
#             logger.info(f"✅ All orders cancelled for {symbol}")
            
#             return {
#                 'success': True,
#                 'result': result
#             }
            
#         except BinanceAPIException as e:
#             logger.error(f"❌ Binance API error cancelling all orders: {e.message}")
#             return {
#                 'success': False,
#                 'error': str(e.message)
#             }
#         except Exception as e:
#             logger.error(f"❌ Error cancelling all orders: {e}")
#             return {
#                 'success': False,
#                 'error': str(e)
#             }
    
#     def get_order_status(self, symbol, order_id):
#         """Check status of an order"""
#         try:
#             if self.use_futures:
#                 order = self.client.futures_get_order(
#                     symbol=symbol,
#                     orderId=order_id
#                 )
#             else:
#                 order = self.client.get_order(
#                     symbol=symbol,
#                     orderId=order_id
#                 )
            
#             return {
#                 'success': True,
#                 'order': order,
#                 'status': order.get('status')
#             }
            
#         except BinanceAPIException as e:
#             logger.error(f"❌ Binance API error getting order status: {e.message}")
#             return {
#                 'success': False,
#                 'error': str(e.message)
#             }
#         except Exception as e:
#             logger.error(f"❌ Error getting order status: {e}")
#             return {
#                 'success': False,
#                 'error': str(e)
#             }
    
#     # ============================================================================
#     # MARKET DATA
#     # ============================================================================
    
#     def get_current_price(self, symbol):
#         """Get current market price for a symbol"""
#         try:
#             if self.use_futures:
#                 ticker = self.client.futures_symbol_ticker(symbol=symbol)
#             else:
#                 ticker = self.client.get_symbol_ticker(symbol=symbol)
            
#             return float(ticker['price'])
            
#         except Exception as e:
#             logger.error(f"❌ Error getting current price for {symbol}: {e}")
#             return None
    
#     def get_symbol_info(self, symbol):
#         """Get trading rules and filters for a symbol"""
#         try:
#             if self.use_futures:
#                 exchange_info = self.client.futures_exchange_info()
#             else:
#                 exchange_info = self.client.get_exchange_info()
            
#             for s in exchange_info['symbols']:
#                 if s['symbol'] == symbol:
#                     return s
            
#             return None
            
#         except Exception as e:
#             logger.error(f"❌ Error getting symbol info for {symbol}: {e}")
#             return None
    
#     def get_account_balance(self):
#         """Get current account balance"""
#         try:
#             if self.use_futures:
#                 account = self.client.futures_account()
#                 balance = float(account.get('availableBalance', 0))
#             else:
#                 account = self.client.get_account()
#                 # Get USDT balance
#                 for asset in account['balances']:
#                     if asset['asset'] == 'USDT':
#                         balance = float(asset['free'])
#                         break
#                 else:
#                     balance = 0
            
#             return balance
            
#         except Exception as e:
#             logger.error(f"❌ Error getting account balance: {e}")
#             return 0


# trading/managers/trade_executor.py
"""
Trade Executor - Updated for Fixed Lot Sizing with Leverage
"""
import logging
from binance.exceptions import BinanceAPIException

logger = logging.getLogger(__name__)


class TradeExecutor:
    """
    Executes trades with fixed lot sizing and leverage support
    """
    
    def __init__(self, client, order_manager, position_manager, config):
        self.client = client
        self.order_manager = order_manager
        self.position_manager = position_manager
        self.config = config
        
        self.use_futures = config.USE_FUTURES
        
        # Set leverage and margin mode on startup
        if self.use_futures:
            self._initialize_leverage_and_margin()
        
        logger.info(f"TradeExecutor initialized for {self._get_market_type()}")
    
    def _get_market_type(self):
        return "FUTURES" if self.use_futures else "SPOT"
    
    # ============================================================================
    # LEVERAGE & MARGIN INITIALIZATION
    # ============================================================================
    
    def _initialize_leverage_and_margin(self):
        """Set leverage and margin mode for all trading symbols"""
        from app_config import AppConfig
        
        leverage = self.config.LEVERAGE
        margin_mode = self.config.MARGIN_MODE
        
        logger.info(f"Initializing {margin_mode} margin with {leverage}x leverage")
        
        for symbol in AppConfig.SYMBOLS:
            try:
                # Set margin type (ISOLATED or CROSSED)
                try:
                    self.client.futures_change_margin_type(
                        symbol=symbol,
                        marginType=margin_mode
                    )
                    logger.info(f"Set {symbol} to {margin_mode} margin")
                except BinanceAPIException as e:
                    # Error code -4046: No need to change margin type
                    if e.code == -4046:
                        logger.debug(f"{symbol} already in {margin_mode} margin")
                    else:
                        raise
                
                # Set leverage
                self.client.futures_change_leverage(
                    symbol=symbol,
                    leverage=leverage
                )
                logger.info(f"Set {symbol} leverage to {leverage}x")
                
            except BinanceAPIException as e:
                logger.warning(f"Could not set leverage/margin for {symbol}: {e.message}")
            except Exception as e:
                logger.error(f"Error initializing {symbol}: {e}")
        
        logger.info(f"✅ Leverage and margin initialized for all symbols")
    
    # ============================================================================
    # POSITION SIZING
    # ============================================================================
    
    def calculate_position_size(self, symbol):
        """
        Calculate position size based on config
        Returns fixed lot size from config
        """
        if self.config.POSITION_SIZING == 'fixed_lots':
            return self.config.POSITION_SIZE_LOTS
        
        # Fallback to fixed lot size
        return self.config.POSITION_SIZE_LOTS
    
    def validate_position_size(self, symbol, quantity):
        """Validate position size against exchange rules"""
        try:
            symbol_info = self.get_symbol_info(symbol)
            if not symbol_info:
                logger.warning(f"Could not get symbol info for {symbol}")
                return True  # Allow if we can't validate
            
            # Check minimum quantity
            for filter_item in symbol_info.get('filters', []):
                if filter_item['filterType'] == 'LOT_SIZE':
                    min_qty = float(filter_item['minQty'])
                    max_qty = float(filter_item['maxQty'])
                    step_size = float(filter_item['stepSize'])
                    
                    if quantity < min_qty:
                        logger.error(f"Position size {quantity} below minimum {min_qty} for {symbol}")
                        return False
                    
                    if quantity > max_qty:
                        logger.error(f"Position size {quantity} above maximum {max_qty} for {symbol}")
                        return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error validating position size: {e}")
            return True  # Allow on error
    
    # ============================================================================
    # ORDER PLACEMENT
    # ============================================================================
    
    def place_market_order(self, symbol, side, quantity=None):
        """
        Place a market order with fixed lot sizing
        """
        try:
            # Use fixed lot size if quantity not provided
            if quantity is None:
                quantity = self.calculate_position_size(symbol)
            
            # Validate position size
            if not self.validate_position_size(symbol, quantity):
                return {
                    'success': False,
                    'error': 'Invalid position size'
                }
            
            logger.info(f"Placing MARKET {side} order: {symbol} {quantity} lots")
            
            if self.use_futures:
                order = self.client.futures_create_order(
                    symbol=symbol,
                    side=side,
                    type='MARKET',
                    quantity=quantity
                )
            else:
                order = self.client.create_order(
                    symbol=symbol,
                    side=side,
                    type='MARKET',
                    quantity=quantity
                )
            
            # Extract order details
            order_id = order['orderId']
            executed_qty = float(order.get('executedQty', quantity))
            
            # Get executed price
            if 'avgPrice' in order and order['avgPrice']:
                executed_price = float(order['avgPrice'])
            elif 'fills' in order and order['fills']:
                total_value = sum(float(fill['price']) * float(fill['qty']) for fill in order['fills'])
                total_qty = sum(float(fill['qty']) for fill in order['fills'])
                executed_price = total_value / total_qty if total_qty > 0 else 0
            else:
                executed_price = self.get_current_price(symbol) or 0
            
            logger.info(f"✅ Market order executed: {order_id} | {executed_qty} @ {executed_price}")
            
            return {
                'success': True,
                'order_id': order_id,
                'status': order.get('status', 'FILLED'),
                'executed_qty': executed_qty,
                'executed_price': executed_price,
                'order': order
            }
            
        except BinanceAPIException as e:
            logger.error(f"❌ Binance API error placing market order: {e.message}")
            return {
                'success': False,
                'error': str(e.message),
                'error_code': e.code
            }
        except Exception as e:
            logger.error(f"❌ Error placing market order: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def place_limit_order(self, symbol, side, quantity, price):
        """Place a limit order"""
        try:
            logger.info(f"Placing LIMIT {side} order: {symbol} {quantity} @ {price}")
            
            if self.use_futures:
                order = self.client.futures_create_order(
                    symbol=symbol,
                    side=side,
                    type='LIMIT',
                    quantity=quantity,
                    price=price,
                    timeInForce='GTC'
                )
            else:
                order = self.client.create_order(
                    symbol=symbol,
                    side=side,
                    type='LIMIT',
                    quantity=quantity,
                    price=price,
                    timeInForce='GTC'
                )
            
            order_id = order['orderId']
            logger.info(f"✅ Limit order placed: {order_id}")
            
            return {
                'success': True,
                'order_id': order_id,
                'status': order.get('status', 'NEW'),
                'price': price,
                'order': order
            }
            
        except BinanceAPIException as e:
            logger.error(f"❌ Binance API error placing limit order: {e.message}")
            return {
                'success': False,
                'error': str(e.message),
                'error_code': e.code
            }
        except Exception as e:
            logger.error(f"❌ Error placing limit order: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def place_stop_market_order(self, symbol, side, quantity, stop_price):
        """Place a stop market order"""
        try:
            logger.info(f"Placing STOP_MARKET {side} order: {symbol} {quantity} @ stop {stop_price}")
            
            if self.use_futures:
                order = self.client.futures_create_order(
                    symbol=symbol,
                    side=side,
                    type='STOP_MARKET',
                    quantity=quantity,
                    stopPrice=stop_price
                )
            else:
                order = self.client.create_order(
                    symbol=symbol,
                    side=side,
                    type='STOP_LOSS',
                    quantity=quantity,
                    stopPrice=stop_price
                )
            
            order_id = order['orderId']
            logger.info(f"✅ Stop market order placed: {order_id}")
            
            return {
                'success': True,
                'order_id': order_id,
                'status': order.get('status', 'NEW'),
                'stop_price': stop_price,
                'order': order
            }
            
        except BinanceAPIException as e:
            logger.error(f"❌ Binance API error placing stop order: {e.message}")
            return {
                'success': False,
                'error': str(e.message),
                'error_code': e.code
            }
        except Exception as e:
            logger.error(f"❌ Error placing stop order: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    # ============================================================================
    # SIGNAL REVERSAL EXECUTION
    # ============================================================================
    
    def execute_reversal_trade(self, symbol, old_position, new_signal_type):
        """
        Execute signal reversal: Close old position + Open new position
        
        Args:
            symbol: Trading pair
            old_position: Current position data
            new_signal_type: New signal ('UPSIDE' or 'DOWNSIDE')
        
        Returns:
            dict: Result of reversal execution
        """
        try:
            logger.info(f"🔄 Executing SIGNAL REVERSAL for {symbol}")
            logger.info(f"   Current: {old_position['side']} position")
            logger.info(f"   New signal: {new_signal_type}")
            
            # Step 1: Close existing position
            close_side = 'SELL' if old_position['side'] == 'BUY' else 'BUY'
            close_result = self.place_market_order(symbol, close_side, old_position['quantity'])
            
            if not close_result['success']:
                logger.error(f"❌ Failed to close position during reversal: {close_result.get('error')}")
                return {
                    'success': False,
                    'error': 'Failed to close old position',
                    'details': close_result
                }
            
            close_price = close_result['executed_price']
            logger.info(f"✅ Closed {old_position['side']} position @ {close_price}")
            
            # Step 2: Open new position in opposite direction
            new_side = 'BUY' if new_signal_type == 'UPSIDE' else 'SELL'
            quantity = self.calculate_position_size(symbol)
            
            open_result = self.place_market_order(symbol, new_side, quantity)
            
            if not open_result['success']:
                logger.error(f"❌ Failed to open new position during reversal: {open_result.get('error')}")
                return {
                    'success': False,
                    'error': 'Failed to open new position',
                    'details': open_result,
                    'old_position_closed': True
                }
            
            open_price = open_result['executed_price']
            logger.info(f"✅ Opened {new_side} position @ {open_price}")
            
            logger.info(f"🔄 Signal reversal completed successfully for {symbol}")
            
            return {
                'success': True,
                'close_result': close_result,
                'open_result': open_result,
                'close_price': close_price,
                'open_price': open_price,
                'new_side': new_side,
                'new_quantity': quantity
            }
            
        except Exception as e:
            logger.error(f"❌ Error during signal reversal: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    # ============================================================================
    # ORDER MANAGEMENT
    # ============================================================================
    
    def cancel_order(self, symbol, order_id):
        """Cancel an existing order"""
        try:
            logger.info(f"Cancelling order {order_id} for {symbol}")
            
            if self.use_futures:
                result = self.client.futures_cancel_order(
                    symbol=symbol,
                    orderId=order_id
                )
            else:
                result = self.client.cancel_order(
                    symbol=symbol,
                    orderId=order_id
                )
            
            logger.info(f"✅ Order cancelled: {order_id}")
            
            return {
                'success': True,
                'order_id': order_id,
                'result': result
            }
            
        except BinanceAPIException as e:
            logger.error(f"❌ Binance API error cancelling order: {e.message}")
            return {
                'success': False,
                'error': str(e.message),
                'error_code': e.code
            }
        except Exception as e:
            logger.error(f"❌ Error cancelling order: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def cancel_all_orders(self, symbol):
        """Cancel all open orders for a symbol"""
        try:
            logger.info(f"Cancelling all orders for {symbol}")
            
            if self.use_futures:
                result = self.client.futures_cancel_all_open_orders(symbol=symbol)
            else:
                result = self.client.cancel_open_orders(symbol=symbol)
            
            logger.info(f"✅ All orders cancelled for {symbol}")
            
            return {
                'success': True,
                'result': result
            }
            
        except BinanceAPIException as e:
            logger.error(f"❌ Binance API error cancelling all orders: {e.message}")
            return {
                'success': False,
                'error': str(e.message)
            }
        except Exception as e:
            logger.error(f"❌ Error cancelling all orders: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_order_status(self, symbol, order_id):
        """Check status of an order"""
        try:
            if self.use_futures:
                order = self.client.futures_get_order(
                    symbol=symbol,
                    orderId=order_id
                )
            else:
                order = self.client.get_order(
                    symbol=symbol,
                    orderId=order_id
                )
            
            return {
                'success': True,
                'order': order,
                'status': order.get('status')
            }
            
        except BinanceAPIException as e:
            logger.error(f"❌ Binance API error getting order status: {e.message}")
            return {
                'success': False,
                'error': str(e.message)
            }
        except Exception as e:
            logger.error(f"❌ Error getting order status: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    # ============================================================================
    # MARKET DATA
    # ============================================================================
    
    def get_current_price(self, symbol):
        """Get current market price"""
        try:
            if self.use_futures:
                ticker = self.client.futures_symbol_ticker(symbol=symbol)
            else:
                ticker = self.client.get_symbol_ticker(symbol=symbol)
            
            return float(ticker['price'])
            
        except Exception as e:
            logger.error(f"❌ Error getting current price for {symbol}: {e}")
            return None
    
    def get_symbol_info(self, symbol):
        """Get trading rules for a symbol"""
        try:
            if self.use_futures:
                exchange_info = self.client.futures_exchange_info()
            else:
                exchange_info = self.client.get_exchange_info()
            
            for s in exchange_info['symbols']:
                if s['symbol'] == symbol:
                    return s
            
            return None
            
        except Exception as e:
            logger.error(f"❌ Error getting symbol info for {symbol}: {e}")
            return None
    
    def get_account_balance(self):
        """Get current account balance"""
        try:
            if self.use_futures:
                account = self.client.futures_account()
                balance = float(account.get('availableBalance', 0))
            else:
                account = self.client.get_account()
                for asset in account['balances']:
                    if asset['asset'] == 'USDT':
                        balance = float(asset['free'])
                        break
                else:
                    balance = 0
            
            return balance
            
        except Exception as e:
            logger.error(f"❌ Error getting account balance: {e}")
            return 0
        

        