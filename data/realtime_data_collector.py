# data/realtime_data_collector.py - CRITICAL FIX FOR INITIAL DATA LOADING
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import time
import logging
import threading
from collections import deque
from typing import Dict, List, Optional, Callable
from binance.exceptions import BinanceAPIException

from app_config import AppConfig

logger = logging.getLogger(__name__)

class RealTimeDataCollector:
    """Real-time data collector optimized for live trading signals"""
    
    def __init__(self, auth_client, use_futures=None):
        """Initialize real-time data collector"""
        self.client = auth_client
        self.use_futures = use_futures if use_futures is not None else AppConfig.USE_FUTURES
        self.market_type = "FUTURES" if self.use_futures else "SPOT"
        
        # Data storage - using deque for efficient memory management
        self.symbol_data = {}
        self.last_signal_time = {}
        self.running = False
        self.shutdown_event = threading.Event()
        
        # Threading
        self.threads = {}
        self.lock = threading.Lock()
        self.main_thread = None
        
        # Callbacks for signal processing
        self.signal_callbacks = []
        self.price_update_callbacks = []
        
        # Debug counters
        self.update_counts = {}
        self.last_debug_time = datetime.now()
        
        logger.info(f"Real-time data collector initialized for {self.market_type} market")
        
    def add_signal_callback(self, callback: Callable):
        """Add callback function for signal notifications"""
        self.signal_callbacks.append(callback)
        logger.info(f"Added signal callback: {callback.__name__}")
        
    def add_price_update_callback(self, callback: Callable):
        """Add callback function for price updates"""
        self.price_update_callbacks.append(callback)
        logger.info(f"Added price update callback: {callback.__name__}")
        
    def initialize_symbol_data(self, symbol: str):
        """Initialize data structure for a symbol"""
        if symbol not in self.symbol_data:
            self.symbol_data[symbol] = {
                'candles': deque(maxlen=AppConfig.MAX_CANDLES_IN_MEMORY),
                'last_update': None,
                'last_signal': None,
                'signal_count': 0,
                'is_ready': False
            }
            self.last_signal_time[symbol] = None
            self.update_counts[symbol] = 0
            logger.debug(f"Initialized data structure for {symbol}")
            
# In realtime_data_collector.py, modify get_initial_data method:

    def get_initial_data(self, symbol: str) -> bool:
        """Get initial historical data from session start (5:30 AM)"""
        try:
            logger.info(f"Loading initial data for {symbol} from session start...")
            
            # Calculate session start time (today at 5:30 AM)
            now = datetime.now()
            session_start = now.replace(hour=5, minute=30, second=0, microsecond=0)
            
            # If we're past today's session start, use today; otherwise use yesterday
            if now < session_start:
                session_start = session_start - timedelta(days=1)
            
            # Convert to milliseconds for Binance API
            session_start_ms = int(session_start.timestamp() * 1000)
            
            if self.use_futures:
                klines = self.client.futures_historical_klines(
                    symbol=symbol,
                    interval=AppConfig.REALTIME_INTERVAL,
                    start_str=session_start_ms
                )
            else:
                klines = self.client.get_historical_klines(
                    symbol=symbol,
                    interval=AppConfig.REALTIME_INTERVAL,
                    start_str=session_start_ms
                )
            
            if not klines:
                logger.error(f"No initial data retrieved for {symbol}")
                return False
            
            logger.info(f"✅ Retrieved {len(klines)} candles for {symbol} from session start")
            
            with self.lock:
                for kline in klines:
                    candle_data = {
                        'timestamp': pd.to_datetime(kline[0], unit='ms').tz_localize('UTC'),
                        'open': float(kline[1]),
                        'high': float(kline[2]),
                        'low': float(kline[3]),
                        'close': float(kline[4]),
                        'volume': float(kline[5]),
                        'quote_volume': float(kline[7]),
                        'trades': int(kline[8]),
                        'close_time': pd.to_datetime(kline[6], unit='ms').tz_localize('UTC')
                    }
                    self.symbol_data[symbol]['candles'].append(candle_data)
                
                if len(self.symbol_data[symbol]['candles']) >= AppConfig.MIN_PERIODS_FOR_SIGNALS:
                    self.symbol_data[symbol]['is_ready'] = True
                    logger.info(f"✅ {symbol} ready with {len(self.symbol_data[symbol]['candles'])} candles")
                else:
                    logger.warning(f"⚠️ {symbol} has insufficient data: {len(self.symbol_data[symbol]['candles'])} candles")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Error getting initial data for {symbol}: {e}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return False

    def get_latest_candle(self, symbol: str) -> Optional[Dict]:
        """
        Get latest COMPLETED candle - GUARANTEED complete by using -2 index
        """
        try:
            if self.use_futures:
                klines = self.client.futures_klines(
                    symbol=symbol,
                    interval=AppConfig.REALTIME_INTERVAL,
                    limit=5  # Get more candles for safety
                )
            else:
                klines = self.client.get_klines(
                    symbol=symbol,
                    interval=AppConfig.REALTIME_INTERVAL,
                    limit=5
                )
            
            if len(klines) < 3:
                logger.warning(f"Insufficient klines for {symbol}: {len(klines)}")
                return None
            
            # CRITICAL FIX: ALWAYS use third-to-last candle (definitely complete)
            # klines[-1] = current forming candle
            # klines[-2] = last closed candle (might still be settling)
            # klines[-3] = definitely complete candle
            kline = klines[-3]
            
            # Make timestamps timezone-aware UTC
            open_time = pd.to_datetime(kline[0], unit='ms').tz_localize('UTC')
            close_time = pd.to_datetime(kline[6], unit='ms').tz_localize('UTC')
            
            candle_data = {
                'timestamp': open_time,
                'open': float(kline[1]),
                'high': float(kline[2]),
                'low': float(kline[3]),
                'close': float(kline[4]),
                'volume': float(kline[5]),
                'close_time': close_time,
                'quote_volume': float(kline[7]),
                'trades': int(kline[8])
            }
            
            logger.debug(f"{symbol}: Retrieved completed candle at {candle_data['timestamp']}")
            return candle_data
            
        except Exception as e:
            logger.error(f"Error getting latest candle for {symbol}: {e}")
            return None

    def update_symbol_data(self, symbol: str) -> bool:
        """Update data for a single symbol - with proper locking"""
        try:
            latest_candle = self.get_latest_candle(symbol)
            if not latest_candle:
                return False
            
            with self.lock:
                # Check if this is a new candle
                last_candles = list(self.symbol_data[symbol]['candles'])
                
                if not last_candles:
                    # First candle
                    self.symbol_data[symbol]['candles'].append(latest_candle)
                    return True
                
                last_timestamp = last_candles[-1]['timestamp']
                new_timestamp = latest_candle['timestamp']
                
                # FIX: Add detailed logging
                logger.debug(f"{symbol}: Comparing timestamps - Last: {last_timestamp}, New: {new_timestamp}")
                
                if new_timestamp <= last_timestamp:
                    # Not a new candle
                    logger.debug(f"{symbol}: No new candle detected")
                    return False
                
                # This is a new completed candle
                self.symbol_data[symbol]['candles'].append(latest_candle)
                self.symbol_data[symbol]['last_update'] = datetime.now()
                
                # Log new candle
                logger.info(f"{symbol}: New candle detected at {latest_candle['timestamp']}")
                
            return True  # Signal that we have new data
            
        except Exception as e:
            logger.error(f"Error updating {symbol}: {e}")
            return False

    def get_symbol_dataframe(self, symbol: str) -> pd.DataFrame:
        """Get current data as DataFrame for analysis"""
        with self.lock:
            candles = list(self.symbol_data[symbol]['candles'])
            
        if not candles:
            logger.warning(f"{symbol}: No candles available for DataFrame")
            return pd.DataFrame()
        
        df = pd.DataFrame(candles)
        
        # CRITICAL FIX: Handle timezone-aware timestamps
        # Convert timezone-aware UTC to naive UTC for consistency with historical processing
        if 'timestamp' in df.columns:
            df['timestamp'] = df['timestamp'].dt.tz_localize(None)
        
        if 'close_time' in df.columns:
            df['close_time'] = df['close_time'].dt.tz_localize(None)
        
        # Add IST datetime column (now using naive UTC timestamps)
        df['datetime_ist'] = df['timestamp'] + timedelta(hours=5, minutes=30)
        
        logger.debug(f"{symbol}: Created DataFrame with {len(df)} rows")
        return df.sort_values('timestamp').reset_index(drop=True)

    def symbol_data_worker(self, symbol: str):
        """Worker thread for updating a single symbol"""
        logger.info(f"🚀 Starting data worker for {symbol}")
        
        sleep_interval = 1
        consecutive_errors = 0
        max_errors = 5
        
        while self.running and not self.shutdown_event.is_set():
            try:
                updated = self.update_symbol_data(symbol)
                
                if updated:
                    consecutive_errors = 0  # Reset error counter on successful update
                    
                    if self.symbol_data[symbol]['is_ready']:
                        df = self.get_symbol_dataframe(symbol)
                        logger.debug(f"{symbol}: Processing {len(df)} candles for signals")
                        
                        # Process all signal callbacks
                        for i, callback in enumerate(self.signal_callbacks):
                            try:
                                logger.debug(f"{symbol}: Calling signal callback #{i+1}")
                                callback(symbol, df)
                            except Exception as e:
                                logger.error(f"Error in signal callback #{i+1} for {symbol}: {e}")
                                import traceback
                                logger.error(f"Traceback: {traceback.format_exc()}")
                else:
                    logger.debug(f"{symbol}: No new data in this cycle")

                # Sleep with periodic shutdown checks
                total_sleep_time = 0
                while total_sleep_time < AppConfig.DATA_REFRESH_RATE:
                    if self.shutdown_event.is_set():
                        logger.info(f"Shutdown event received, worker for {symbol} exiting sleep early.")
                        break
                    time.sleep(sleep_interval)
                    total_sleep_time += sleep_interval

            except Exception as e:
                consecutive_errors += 1
                logger.error(f"Error in data worker for {symbol} (Error #{consecutive_errors}): {e}")
                
                if consecutive_errors >= max_errors:
                    logger.error(f"Too many consecutive errors for {symbol}, stopping worker")
                    break
                    
                if self.shutdown_event.is_set():
                    break
                    
                # Exponential backoff for errors
                backoff_time = min(2 ** consecutive_errors, 60)
                logger.info(f"{symbol}: Backing off for {backoff_time} seconds due to errors")
                time.sleep(backoff_time)
        
        logger.info(f"✅ Worker thread for {symbol} has exited cleanly")

    def single_threaded_worker(self, symbols: List[str]):
        """Single-threaded worker for all symbols"""
        logger.info("🔄 Running single-threaded data collection")
        
        sleep_interval = 1
        consecutive_errors = 0
        max_errors = 5

        while self.running and not self.shutdown_event.is_set():
            try:
                updated_symbols = []
                
                for symbol in symbols:
                    if self.shutdown_event.is_set():
                        logger.info("Shutdown event received, single-threaded worker breaking.")
                        break
                        
                    if not self.symbol_data[symbol]['is_ready']:
                        logger.debug(f"{symbol}: Not ready, skipping")
                        continue
                        
                    if self.update_symbol_data(symbol):
                        updated_symbols.append(symbol)
                
                # Process callbacks for updated symbols
                for symbol in updated_symbols:
                    if self.shutdown_event.is_set():
                        break
                        
                    df = self.get_symbol_dataframe(symbol)
                    logger.debug(f"{symbol}: Processing {len(df)} candles for signals")
                    
                    for i, callback in enumerate(self.signal_callbacks):
                        try:
                            logger.debug(f"{symbol}: Calling signal callback #{i+1}")
                            callback(symbol, df)
                        except Exception as e:
                            logger.error(f"Error in signal callback #{i+1} for {symbol}: {e}")
                
                # Periodic debug logging
                current_time = datetime.now()
                if (current_time - self.last_debug_time).total_seconds() > 60:  # Every minute
                    self.log_debug_status()
                    self.last_debug_time = current_time
                
                # Sleep with periodic shutdown checks
                total_sleep_time = 0
                while total_sleep_time < AppConfig.DATA_REFRESH_RATE:
                    if self.shutdown_event.is_set():
                        break
                    time.sleep(sleep_interval)
                    total_sleep_time += sleep_interval

            except Exception as e:
                consecutive_errors += 1
                logger.error(f"Error in single-threaded worker (Error #{consecutive_errors}): {e}")
                
                if consecutive_errors >= max_errors:
                    logger.error("Too many consecutive errors in single-threaded worker, stopping")
                    break
                    
                if self.shutdown_event.is_set():
                    break
                    
                # Exponential backoff for errors
                backoff_time = min(2 ** consecutive_errors, 60)
                logger.info(f"Single-threaded worker: Backing off for {backoff_time} seconds due to errors")
                time.sleep(backoff_time)
        
        logger.info("✅ Single-threaded worker has exited cleanly")
    
    def log_debug_status(self):
        """Log debug status of all symbols"""
        logger.info("="*50)
        logger.info("🔍 DATA COLLECTOR STATUS REPORT")
        logger.info("="*50)
        
        for symbol, data in self.symbol_data.items():
            update_count = self.update_counts.get(symbol, 0)
            candle_count = len(data['candles'])
            last_update = data['last_update']
            
            logger.info(f"{symbol}:")
            logger.info(f"  - Ready: {data['is_ready']}")
            logger.info(f"  - Candles: {candle_count}")
            logger.info(f"  - Updates: {update_count}")
            logger.info(f"  - Last Update: {last_update}")
        
        logger.info("="*50)
    
    def start_realtime_collection(self, symbols: List[str]):
        """Start real-time data collection for multiple symbols"""
        logger.info(f"🚀 Starting real-time collection for {len(symbols)} symbols...")
        
        self.shutdown_event.clear()
        
        # Initialize all symbols
        for symbol in symbols:
            self.initialize_symbol_data(symbol)
            
            if not self.get_initial_data(symbol):
                logger.error(f"Failed to initialize data for {symbol}")
                continue
        
        # Filter to only ready symbols
        ready_symbols = [s for s in symbols if self.symbol_data[s]['is_ready']]
        
        if not ready_symbols:
            logger.error("No symbols are ready for real-time collection")
            return
        
        logger.info(f"✅ {len(ready_symbols)} symbols ready for real-time collection")
        
        self.running = True
        
        def run_collection():
            try:
                if AppConfig.USE_THREADING and len(ready_symbols) > 1:
                    logger.info(f"Starting multi-threaded collection for {len(ready_symbols)} symbols")
                    
                    for symbol in ready_symbols:
                        thread = threading.Thread(
                            target=self.symbol_data_worker,
                            args=(symbol,),
                            name=f"DataWorker-{symbol}",
                            daemon=True
                        )
                        thread.start()
                        self.threads[symbol] = thread
                        logger.info(f"Started thread for {symbol}")
                    
                    # Wait for all threads to complete
                    for symbol, thread in self.threads.items():
                        thread.join()
                        logger.info(f"Thread for {symbol} completed")
                else:
                    logger.info("Starting single-threaded collection")
                    self.single_threaded_worker(ready_symbols)
                    
            except Exception as e:
                logger.error(f"Error in collection thread: {e}")
                import traceback
                logger.error(f"Traceback: {traceback.format_exc()}")
            finally:
                logger.info("Collection thread finished")
        
        self.main_thread = threading.Thread(
            target=run_collection,
            name="DataCollector-Main",
            daemon=True
        )
        self.main_thread.start()
        
        logger.info("✅ Real-time data collection started in background thread")
    
    def stop_collection(self):
        """Stop real-time data collection"""
        logger.info("🛑 Stopping real-time data collection...")
        
        self.running = False
        self.shutdown_event.set()
        
        # Give threads time to shut down gracefully
        time.sleep(0.5)
        
        # Check and wait for worker threads
        alive_threads = []
        for symbol, thread in list(self.threads.items()):
            if thread.is_alive():
                alive_threads.append((symbol, thread))
                logger.info(f"Waiting for {symbol} thread to stop...")
        
        # Wait for threads with timeout
        start_wait = time.time()
        while alive_threads and (time.time() - start_wait) < 10:
            for symbol, thread in alive_threads[:]:
                thread.join(timeout=1)
                if not thread.is_alive():
                    logger.info(f"✅ Stopped thread for {symbol}")
                    alive_threads.remove((symbol, thread))
            time.sleep(0.1)
        
        # Check main thread
        if self.main_thread and self.main_thread.is_alive():
            logger.info("Waiting for main data collection thread to stop...")
            self.main_thread.join(timeout=5)
            if self.main_thread.is_alive():
                logger.warning("⚠️ Main data collection thread did not stop gracefully")
            else:
                logger.info("✅ Main data collection thread stopped")
        
        # Log any threads that didn't stop
        for symbol, thread in alive_threads:
            if thread.is_alive():
                logger.warning(f"⚠️ Thread for {symbol} did not stop gracefully (daemon thread will be terminated)")
        
        # Clear references
        self.threads.clear()
        self.main_thread = None
        
        logger.info("✅ Real-time data collection stopped successfully")
    
    def get_symbol_status(self) -> Dict:
        """Get status of all symbols"""
        status = {}
        
        with self.lock:
            for symbol, data in self.symbol_data.items():
                status[symbol] = {
                    'is_ready': data['is_ready'],
                    'candle_count': len(data['candles']),
                    'last_update': data['last_update'],
                    'signal_count': data['signal_count'],
                    'last_signal': data['last_signal'],
                    'update_count': self.update_counts.get(symbol, 0)
                }
        
        return status