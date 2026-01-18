# # trading/order_manager.py
# import logging
# from datetime import datetime

# # Import AppConfig
# from app_config import AppConfig

# logger = logging.getLogger(__name__)

# class OrderManager:
#     """Tracks all orders and their states"""
    
#     def __init__(self):
#         self.orders = {}  # order_id -> order_data
#         self.open_orders = {}  # symbol -> [order_ids]
#         self.logger = logger
    
#     # ... rest of the OrderManager class remains the same ...
    
#     def add_order(self, order_data):
#         """Add a new order to tracking"""
#         order_id = order_data['order_id']
#         self.orders[order_id] = {
#             'order_id': order_id,
#             'symbol': order_data['symbol'],
#             'side': order_data['side'],
#             'type': order_data['type'],
#             'quantity': order_data['quantity'],
#             'price': order_data.get('price', 0),
#             'status': order_data['status'],
#             'created_at': datetime.now(),
#             'updated_at': datetime.now(),
#             'executed_quantity': 0,
#             'executed_price': 0
#         }
        
#         # Add to open orders if not filled
#         if order_data['status'] not in ['FILLED', 'CANCELED']:
#             symbol = order_data['symbol']
#             if symbol not in self.open_orders:
#                 self.open_orders[symbol] = []
#             self.open_orders[symbol].append(order_id)
        
#         self.logger.info(f"Order added to tracking: {order_id}")
    
#     def update_order_status(self, order_id, status, update_data):
#         """Update order status"""
#         if order_id not in self.orders:
#             self.logger.warning(f"Order {order_id} not found for update")
#             return False
        
#         order = self.orders[order_id]
#         order['status'] = status
#         order['updated_at'] = datetime.now()
        
#         # Update additional data
#         for key, value in update_data.items():
#             order[key] = value
        
#         # Remove from open orders if filled or cancelled
#         if status in ['FILLED', 'CANCELED']:
#             symbol = order['symbol']
#             if symbol in self.open_orders and order_id in self.open_orders[symbol]:
#                 self.open_orders[symbol].remove(order_id)
#                 if not self.open_orders[symbol]:
#                     del self.open_orders[symbol]
        
#         self.logger.info(f"Order {order_id} status updated to {status}")
#         return True
    
#     def get_order(self, order_id):
#         """Get order details"""
#         return self.orders.get(order_id)
    
#     def get_open_orders(self, symbol=None):
#         """Get all open orders, optionally filtered by symbol"""
#         if symbol:
#             order_ids = self.open_orders.get(symbol, [])
#             return [self.orders[oid] for oid in order_ids]
        
#         all_open_orders = []
#         for order_ids in self.open_orders.values():
#             all_open_orders.extend([self.orders[oid] for oid in order_ids])
        
#         return all_open_orders
    
#     def get_orders_by_symbol(self, symbol):
#         """Get all orders for a specific symbol"""
#         return [order for order in self.orders.values() if order['symbol'] == symbol]
    
#     def get_order_history(self, limit=50):
#         """Get recent order history"""
#         sorted_orders = sorted(
#             self.orders.values(),
#             key=lambda x: x['created_at'],
#             reverse=True
#         )
#         return sorted_orders[:limit]



# trading/managers/order_manager.py
"""
Order Manager - Tracks all orders for 3-slot system
"""
import logging
from datetime import datetime,timedelta
from typing import Dict, List, Optional



from app_config import AppConfig

logger = logging.getLogger(__name__)


class OrderManager:
    """
    Tracks all orders and their states
    Enhanced for 3-slot signal reversal system
    """
    
    def __init__(self):
        self.orders = {}  # order_id -> order_data
        self.open_orders = {}  # symbol -> [order_ids]
        self.order_count = 0
        
        # Statistics
        self.stats = {
            'total_orders': 0,
            'filled_orders': 0,
            'canceled_orders': 0,
            'failed_orders': 0,
            'reversal_orders': 0
        }
        
        logger.info("OrderManager initialized")
    
    # ============================================================================
    # ORDER TRACKING
    # ============================================================================
    
    def add_order(self, order_data: Dict):
        """
        Add a new order to tracking
        
        Args:
            order_data: Dict with order information
                - order_id: Order ID
                - symbol: Trading pair
                - side: BUY or SELL
                - type: MARKET, LIMIT, etc.
                - quantity: Order quantity
                - price: Order price
                - status: Order status
                - is_reversal: (optional) If this is a reversal order
        """
        order_id = order_data['order_id']
        
        self.orders[order_id] = {
            'order_id': order_id,
            'symbol': order_data['symbol'],
            'side': order_data['side'],
            'type': order_data.get('type', 'MARKET'),
            'quantity': order_data['quantity'],
            'price': order_data.get('price', 0),
            'status': order_data.get('status', 'NEW'),
            'created_at': datetime.now(),
            'updated_at': datetime.now(),
            'executed_quantity': order_data.get('executed_qty', 0),
            'executed_price': order_data.get('executed_price', 0),
            'is_reversal': order_data.get('is_reversal', False),
            'original_order_id': order_data.get('original_order_id', None)
        }
        
        self.order_count += 1
        self.stats['total_orders'] += 1
        
        # Track reversal orders
        if order_data.get('is_reversal'):
            self.stats['reversal_orders'] += 1
        
        # Add to open orders if not immediately filled
        if order_data.get('status', 'NEW') not in ['FILLED', 'CANCELED', 'REJECTED']:
            symbol = order_data['symbol']
            if symbol not in self.open_orders:
                self.open_orders[symbol] = []
            self.open_orders[symbol].append(order_id)
        
        logger.info(f"📋 Order added: {order_id} | {order_data['symbol']} {order_data['side']} "
                   f"{order_data['quantity']} @ {order_data.get('price', 'MARKET')}")
        
        if order_data.get('is_reversal'):
            logger.info(f"🔄 Reversal order tracked")
    
    def update_order_status(self, order_id: str, status: str, update_data: Dict = None):
        """
        Update order status
        
        Args:
            order_id: Order ID
            status: New status (FILLED, CANCELED, etc.)
            update_data: Additional data to update
            
        Returns:
            bool: True if updated, False if order not found
        """
        if order_id not in self.orders:
            logger.warning(f"Order {order_id} not found for update")
            return False
        
        order = self.orders[order_id]
        old_status = order['status']
        order['status'] = status
        order['updated_at'] = datetime.now()
        
        # Update additional data
        if update_data:
            for key, value in update_data.items():
                order[key] = value
        
        # Update statistics
        if status == 'FILLED' and old_status != 'FILLED':
            self.stats['filled_orders'] += 1
        elif status == 'CANCELED' and old_status != 'CANCELED':
            self.stats['canceled_orders'] += 1
        elif status in ['REJECTED', 'EXPIRED'] and old_status not in ['REJECTED', 'EXPIRED']:
            self.stats['failed_orders'] += 1
        
        # Remove from open orders if terminal state
        if status in ['FILLED', 'CANCELED', 'REJECTED', 'EXPIRED']:
            symbol = order['symbol']
            if symbol in self.open_orders and order_id in self.open_orders[symbol]:
                self.open_orders[symbol].remove(order_id)
                if not self.open_orders[symbol]:
                    del self.open_orders[symbol]
        
        logger.info(f"📋 Order {order_id} status: {old_status} → {status}")
        return True
    
    def mark_order_filled(self, order_id: str, executed_qty: float, executed_price: float):
        """
        Mark order as filled with execution details
        
        Args:
            order_id: Order ID
            executed_qty: Executed quantity
            executed_price: Executed price
        """
        update_data = {
            'executed_quantity': executed_qty,
            'executed_price': executed_price
        }
        self.update_order_status(order_id, 'FILLED', update_data)
    
    # ============================================================================
    # ORDER QUERIES
    # ============================================================================
    
    def get_order(self, order_id: str) -> Optional[Dict]:
        """Get order details by ID"""
        return self.orders.get(order_id)
    
    def get_open_orders(self, symbol: str = None) -> List[Dict]:
        """
        Get all open orders
        
        Args:
            symbol: Optional symbol filter
            
        Returns:
            List of open orders
        """
        if symbol:
            order_ids = self.open_orders.get(symbol, [])
            return [self.orders[oid] for oid in order_ids if oid in self.orders]
        
        all_open_orders = []
        for order_ids in self.open_orders.values():
            all_open_orders.extend([self.orders[oid] for oid in order_ids if oid in self.orders])
        
        return all_open_orders
    
    def get_orders_by_symbol(self, symbol: str) -> List[Dict]:
        """Get all orders for a specific symbol"""
        return [order for order in self.orders.values() if order['symbol'] == symbol]
    
    def get_order_history(self, limit: int = 50) -> List[Dict]:
        """
        Get recent order history
        
        Args:
            limit: Maximum number of orders to return
            
        Returns:
            List of recent orders (most recent first)
        """
        sorted_orders = sorted(
            self.orders.values(),
            key=lambda x: x['created_at'],
            reverse=True
        )
        return sorted_orders[:limit]
    
    def get_filled_orders(self, limit: int = 50) -> List[Dict]:
        """Get recent filled orders"""
        filled = [order for order in self.orders.values() if order['status'] == 'FILLED']
        sorted_filled = sorted(filled, key=lambda x: x['updated_at'], reverse=True)
        return sorted_filled[:limit]
    
    def get_reversal_orders(self, limit: int = 20) -> List[Dict]:
        """Get recent reversal orders"""
        reversal = [order for order in self.orders.values() if order.get('is_reversal', False)]
        sorted_reversal = sorted(reversal, key=lambda x: x['created_at'], reverse=True)
        return sorted_reversal[:limit]
    
    # ============================================================================
    # ORDER STATISTICS
    # ============================================================================
    
    def get_order_statistics(self) -> Dict:
        """Get order statistics"""
        return {
            'total_orders': self.stats['total_orders'],
            'filled_orders': self.stats['filled_orders'],
            'canceled_orders': self.stats['canceled_orders'],
            'failed_orders': self.stats['failed_orders'],
            'reversal_orders': self.stats['reversal_orders'],
            'open_orders': sum(len(orders) for orders in self.open_orders.values()),
            'fill_rate': (self.stats['filled_orders'] / self.stats['total_orders'] * 100) 
                        if self.stats['total_orders'] > 0 else 0,
            'reversal_rate': (self.stats['reversal_orders'] / self.stats['total_orders'] * 100)
                           if self.stats['total_orders'] > 0 else 0
        }
    
    def get_order_summary(self) -> Dict:
        """Get comprehensive order summary"""
        stats = self.get_order_statistics()
        
        # Get orders by status
        orders_by_status = {}
        for order in self.orders.values():
            status = order['status']
            orders_by_status[status] = orders_by_status.get(status, 0) + 1
        
        # Get orders by type
        orders_by_type = {}
        for order in self.orders.values():
            order_type = order['type']
            orders_by_type[order_type] = orders_by_type.get(order_type, 0) + 1
        
        return {
            'statistics': stats,
            'orders_by_status': orders_by_status,
            'orders_by_type': orders_by_type,
            'open_orders_by_symbol': {
                symbol: len(order_ids) 
                for symbol, order_ids in self.open_orders.items()
            }
        }
    
    # ============================================================================
    # CLEANUP & MAINTENANCE
    # ============================================================================
    
    def cleanup_old_orders(self, days: int = 7):
        """
        Remove old orders from memory
        
        Args:
            days: Keep orders from last N days
        """
        cutoff_time = datetime.now() - timedelta(days=days)
        
        orders_to_remove = []
        for order_id, order in self.orders.items():
            # Only remove old terminal state orders
            if order['status'] in ['FILLED', 'CANCELED', 'REJECTED', 'EXPIRED']:
                if order['updated_at'] < cutoff_time:
                    orders_to_remove.append(order_id)
        
        for order_id in orders_to_remove:
            del self.orders[order_id]
        
        if orders_to_remove:
            logger.info(f"Cleaned up {len(orders_to_remove)} old orders")
    
    def reset_statistics(self):
        """Reset order statistics"""
        self.stats = {
            'total_orders': 0,
            'filled_orders': 0,
            'canceled_orders': 0,
            'failed_orders': 0,
            'reversal_orders': 0
        }
        logger.info("Order statistics reset")
    
    # ============================================================================
    # REPORTING
    # ============================================================================
    
    def print_order_status(self):
        """Print current order status"""
        stats = self.get_order_statistics()
        
        print("\n" + "="*60)
        print("ORDER STATUS")
        print("="*60)
        print(f"Total Orders: {stats['total_orders']}")
        print(f"Filled: {stats['filled_orders']} ({stats['fill_rate']:.1f}%)")
        print(f"Canceled: {stats['canceled_orders']}")
        print(f"Failed: {stats['failed_orders']}")
        print(f"Reversal Orders: {stats['reversal_orders']} ({stats['reversal_rate']:.1f}%)")
        print(f"Currently Open: {stats['open_orders']}")
        print("="*60 + "\n")
    
    def get_last_order_for_symbol(self, symbol: str) -> Optional[Dict]:
        """Get most recent order for a symbol"""
        symbol_orders = self.get_orders_by_symbol(symbol)
        if not symbol_orders:
            return None
        
        return max(symbol_orders, key=lambda x: x['created_at'])