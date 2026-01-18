# web/trading_routes.py
"""
Trading API Routes - Updated to use unified managers
"""
from flask import Blueprint, jsonify, request
from datetime import datetime

trading_bp = Blueprint('trading', __name__, url_prefix='/api/trading')

# Global trading engine instance
trading_engine = None

def set_trading_engine(engine):
    """Set the global trading engine instance"""
    global trading_engine
    trading_engine = engine

# ============================================================================
# ENGINE CONTROL ROUTES
# ============================================================================

@trading_bp.route('/start', methods=['POST'])
def start_trading():
    """Start the trading engine"""
    if not trading_engine:
        return jsonify({'success': False, 'message': 'Trading engine not initialized'}), 500
    try:
        trading_engine.start()
        return jsonify({'success': True, 'message': 'Trading engine started'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@trading_bp.route('/stop', methods=['POST'])
def stop_trading():
    """Stop the trading engine"""
    if not trading_engine:
        return jsonify({'success': False, 'message': 'Trading engine not initialized'}), 500
    try:
        trading_engine.stop()
        return jsonify({'success': True, 'message': 'Trading engine stopped'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@trading_bp.route('/emergency_stop', methods=['POST'])
def emergency_stop():
    """Emergency stop - close all positions immediately"""
    if not trading_engine:
        return jsonify({'success': False, 'message': 'Trading engine not initialized'}), 500
    try:
        trading_engine.emergency_stop()
        return jsonify({'success': True, 'message': 'Emergency stop completed - all positions closed'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# ============================================================================
# STATUS ROUTES
# ============================================================================

@trading_bp.route('/status', methods=['GET'])
def get_trading_status():
    """Get basic trading status"""
    if not trading_engine:
        return jsonify({'error': 'Trading engine not initialized'}), 500
    try:
        status = trading_engine.get_status()
        return jsonify(status)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@trading_bp.route('/detailed_status', methods=['GET'])
def get_detailed_status():
    """Get comprehensive trading status for dashboard"""
    if not trading_engine:
        return jsonify({'error': 'Trading engine not initialized'}), 500
    try:
        detailed = trading_engine.get_detailed_status()
        return jsonify(detailed)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ACCOUNT & BALANCE ROUTES (Using AccountManager)
# ============================================================================

@trading_bp.route('/account', methods=['GET'])
def get_account():
    """Get complete account summary"""
    if not trading_engine:
        return jsonify({'error': 'Trading engine not initialized'}), 500
    try:
        account_summary = trading_engine.account_manager.get_account_summary()
        return jsonify(account_summary)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@trading_bp.route('/account_balance', methods=['GET'])
def get_account_balance():
    """Get account balance information"""
    if not trading_engine:
        return jsonify({'error': 'Trading engine not initialized'}), 500
    try:
        account_summary = trading_engine.account_manager.get_account_summary()
        return jsonify(account_summary['balance'])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@trading_bp.route('/portfolio', methods=['GET'])
def get_portfolio():
    """Get portfolio summary (alias for account balance)"""
    if not trading_engine:
        return jsonify({'error': 'Trading engine not initialized'}), 500
    try:
        portfolio = trading_engine.account_manager.get_portfolio_summary()
        return jsonify(portfolio)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# POSITION ROUTES (Using PositionManager)
# ============================================================================

@trading_bp.route('/positions', methods=['GET'])
def get_positions():
    """Get all open positions"""
    if not trading_engine:
        return jsonify({'error': 'Trading engine not initialized'}), 500
    try:
        positions = trading_engine.position_manager.get_all_positions()
        return jsonify({'positions': list(positions.values())})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@trading_bp.route('/positions/realtime', methods=['GET'])
def get_realtime_positions():
    """Get real-time position data with summary"""
    if not trading_engine:
        return jsonify({'error': 'Trading engine not initialized'}), 500
    try:
        position_summary = trading_engine.position_manager.get_position_summary()
        return jsonify(position_summary)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@trading_bp.route('/positions/history', methods=['GET'])
def get_position_history():
    """Get closed position history"""
    if not trading_engine:
        return jsonify({'error': 'Trading engine not initialized'}), 500
    try:
        limit = request.args.get('limit', 50, type=int)
        history = trading_engine.position_manager.get_closed_positions(limit=limit)
        return jsonify({'position_history': history})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@trading_bp.route('/close_position', methods=['POST'])
def close_position():
    """Manually close a position"""
    if not trading_engine:
        return jsonify({'error': 'Trading engine not initialized'}), 500
    
    data = request.get_json()
    symbol = data.get('symbol')
    reason = data.get('reason', 'Manual close')
    
    if not symbol:
        return jsonify({'error': 'Symbol is required'}), 400
    
    try:
        # Check if position exists
        position = trading_engine.position_manager.get_position(symbol)
        if not position:
            return jsonify({'error': f'No open position for {symbol}'}), 404
        
        # Get current price
        current_price = trading_engine.executor.get_current_price(symbol)
        if not current_price:
            return jsonify({'error': 'Could not get current price'}), 500
        
        # Close position
        trading_engine._close_position(symbol, current_price, datetime.now(), reason)
        
        return jsonify({
            'success': True,
            'message': f'Position for {symbol} closed successfully',
            'symbol': symbol,
            'close_price': current_price
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# ============================================================================
# PERFORMANCE & P&L ROUTES (Using AccountManager)
# ============================================================================

@trading_bp.route('/performance', methods=['GET'])
def get_performance():
    """Get performance metrics"""
    if not trading_engine:
        return jsonify({'error': 'Trading engine not initialized'}), 500
    try:
        performance = trading_engine.account_manager.get_performance_metrics()
        return jsonify(performance)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@trading_bp.route('/pnl/performance', methods=['GET'])
def get_performance_data():
    """Get comprehensive performance data"""
    if not trading_engine:
        return jsonify({'error': 'Trading engine not initialized'}), 500
    try:
        days = request.args.get('days', 30, type=int)
        
        performance = trading_engine.account_manager.get_performance_metrics()
        daily_performance = trading_engine.account_manager.get_daily_performance(days=days)
        
        return jsonify({
            'performance': performance,
            'daily_performance': daily_performance
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@trading_bp.route('/pnl/equity_curve', methods=['GET'])
def get_equity_curve():
    """Get equity curve data"""
    if not trading_engine:
        return jsonify({'error': 'Trading engine not initialized'}), 500
    try:
        days = request.args.get('days', 30, type=int)
        equity_curve = trading_engine.account_manager.get_equity_curve(days=days)
        return jsonify({'equity_curve': equity_curve})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@trading_bp.route('/pnl/summary', methods=['GET'])
def get_pnl_summary():
    """Get P&L summary"""
    if not trading_engine:
        return jsonify({'error': 'Trading engine not initialized'}), 500
    try:
        account_summary = trading_engine.account_manager.get_account_summary()
        position_summary = trading_engine.position_manager.get_position_summary()
        
        return jsonify({
            'unrealized_pnl': position_summary['total_unrealized_pnl'],
            'realized_pnl': position_summary['total_realized_pnl'],
            'total_pnl': account_summary['pnl']['total_pnl'],
            'daily_pnl': trading_engine._get_daily_pnl()
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# TRADE HISTORY ROUTES (Using AccountManager)
# ============================================================================

@trading_bp.route('/trades/history', methods=['GET'])
def get_trade_history():
    """Get trade history"""
    if not trading_engine:
        return jsonify({'error': 'Trading engine not initialized'}), 500
    try:
        limit = request.args.get('limit', 50, type=int)
        trade_history = trading_engine.account_manager.get_trade_history(limit=limit)
        return jsonify({'trade_history': trade_history})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@trading_bp.route('/trades/today', methods=['GET'])
def get_today_trades():
    """Get today's trades"""
    if not trading_engine:
        return jsonify({'error': 'Trading engine not initialized'}), 500
    try:
        today_trades = trading_engine._get_today_trades()
        return jsonify({
            'today_trades': today_trades,
            'total_trades': len(today_trades),
            'total_pnl': sum(t.get('pnl', 0) for t in today_trades)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# ORDER ROUTES
# ============================================================================

@trading_bp.route('/orders', methods=['GET'])
def get_orders():
    """Get open orders"""
    if not trading_engine:
        return jsonify({'error': 'Trading engine not initialized'}), 500
    try:
        orders = trading_engine.order_manager.get_open_orders()
        return jsonify({'orders': orders})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@trading_bp.route('/orders/history', methods=['GET'])
def get_order_history():
    """Get order history"""
    if not trading_engine:
        return jsonify({'error': 'Trading engine not initialized'}), 500
    try:
        limit = request.args.get('limit', 50, type=int)
        order_history = trading_engine.order_manager.get_order_history(limit=limit)
        return jsonify({'order_history': order_history})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# RISK ROUTES
# ============================================================================

@trading_bp.route('/risk/metrics', methods=['GET'])
def get_risk_metrics():
    """Get risk metrics"""
    if not trading_engine:
        return jsonify({'error': 'Trading engine not initialized'}), 500
    try:
        risk_metrics = trading_engine.risk_manager.get_risk_metrics()
        return jsonify(risk_metrics)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@trading_bp.route('/risk/summary', methods=['GET'])
def get_risk_summary():
    """Get risk summary"""
    if not trading_engine:
        return jsonify({'error': 'Trading engine not initialized'}), 500
    try:
        risk_summary = trading_engine.risk_manager.get_risk_summary()
        return jsonify(risk_summary)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================================================
# STATISTICS ROUTES
# ============================================================================

@trading_bp.route('/stats/daily', methods=['GET'])
def get_daily_stats():
    """Get daily statistics"""
    if not trading_engine:
        return jsonify({'error': 'Trading engine not initialized'}), 500
    try:
        days = request.args.get('days', 30, type=int)
        daily_stats = trading_engine.account_manager.get_daily_performance(days=days)
        return jsonify({'daily_stats': daily_stats})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@trading_bp.route('/stats/overview', methods=['GET'])
def get_stats_overview():
    """Get statistics overview with slot information"""
    if not trading_engine:
        return jsonify({'error': 'Trading engine not initialized'}), 500
    try:
        account_summary = trading_engine.account_manager.get_account_summary()
        position_summary = trading_engine.position_manager.get_position_summary()
        risk_metrics = trading_engine.risk_manager.get_risk_metrics()
        
        # 🆕 Add slot and reversal statistics
        engine_stats = trading_engine.stats
        
        return jsonify({
            'account': {
                'balance': account_summary['balance']['current_balance'],
                'equity': account_summary['equity']['total_equity'],
                'total_pnl': account_summary['pnl']['total_pnl']
            },
            'positions': {
                'open_count': position_summary['total_positions'],
                'unrealized_pnl': position_summary['total_unrealized_pnl'],
                'slot_allocation': position_summary.get('slot_allocation', {})  # 🆕
            },
            'performance': account_summary['performance'],
            'risk': {
                'risk_level': risk_metrics['risk_level'],
                'health_score': risk_metrics['account_health_score']
            },
            'engine_stats': {  # 🆕 Add engine statistics
                'signals_processed': engine_stats.get('signals_processed', 0),
                'trades_executed': engine_stats.get('trades_executed', 0),
                'reversals_executed': engine_stats.get('reversals_executed', 0),
                'signals_ignored_no_slots': engine_stats.get('signals_ignored_no_slots', 0)
            }
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    

@trading_bp.route('/positions/slots', methods=['GET'])
def get_slot_status():
    """Get 3-slot allocation status"""
    if not trading_engine:
        return jsonify({'error': 'Trading engine not initialized'}), 500
    try:
        slot_summary = trading_engine.position_manager.get_slot_summary()
        slot_performance = trading_engine.account_manager.get_slot_performance()
        
        return jsonify({
            'slot_allocation': slot_summary,
            'slot_performance': slot_performance
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500    
# ============================================================================
# HEALTH CHECK
# ============================================================================

@trading_bp.route('/health', methods=['GET'])
def health_check():
    """API health check"""
    if not trading_engine:
        return jsonify({
            'status': 'error',
            'message': 'Trading engine not initialized'
        }), 500
    
    return jsonify({
        'status': 'ok',
        'engine_running': trading_engine.running,
        'timestamp': datetime.now().isoformat()
    })

# ============================================================================
# ERROR HANDLERS
# ============================================================================

@trading_bp.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@trading_bp.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500