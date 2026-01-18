

# signals/realtime_signal_generator.py - REFACTORED VERSION
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging
import csv
import os
from typing import Dict, List, Optional, Tuple

from app_config import AppConfig, SignalConfig
from signals.technical_indicators import TechnicalIndicators

logger = logging.getLogger(__name__)

class RealTimeSignalGenerator:
    """Real-time signal generator for VWAP + Zero Lag EMA strategy with historical backfill"""
    
    def __init__(self, zero_lag_length=None, zl_band_multiplier=None):
        self.zero_lag_length = zero_lag_length or AppConfig.ZERO_LAG_LENGTH
        self.zl_band_multiplier = zl_band_multiplier or AppConfig.ZL_BAND_MULTIPLIER
        
        # Initialize technical indicators class - THIS IS THE ONLY PLACE FOR CALCULATIONS
        self.tech_indicators = TechnicalIndicators(
            zero_lag_length=self.zero_lag_length,
            zl_band_multiplier=self.zl_band_multiplier
        )
        
        # Signal tracking
        self.last_signals = {}
        self.signal_cooldowns = {}
        self.signal_counts = {}
        
        # Signal persistence
        self.signals_file = None
        if AppConfig.SAVE_SIGNALS_TO_FILE:
            self.setup_signal_logging()
        
        self.last_processed_candles = {}
        logger.info(f"Real-time signal generator initialized - ZL Length: {self.zero_lag_length}")
    
    def setup_signal_logging(self):
        """Setup CSV file for signal logging"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        self.signals_file = f"trading_signals_{timestamp}.csv"
        
        # Create signals directory
        os.makedirs('signals_output', exist_ok=True)
        self.signals_file = f"signals_output/{self.signals_file}"
        
        # Write header
        with open(self.signals_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                'timestamp', 'symbol', 'signal_type', 
                'current_price', 'vwap', 'zero_lag_ema', 'percentage_diff',
                'market_type'
            ])
        
        logger.info(f"Signal logging enabled: {self.signals_file}")
    
    def detect_crossover_signal(self, vwap_current, vwap_prev, zlema_current, zlema_prev):
        """Detect crossover signals between VWAP and Zero Lag EMA"""
        
        # Check for valid values
        if any(pd.isna([vwap_current, vwap_prev, zlema_current, zlema_prev])):
            return None
        
        # Buy signal: Zero Lag EMA crosses above VWAP
        if zlema_current > vwap_current and zlema_prev <= vwap_prev:
            return 'BUY'
        
        # Sell signal: Zero Lag EMA crosses below VWAP
        elif zlema_current < vwap_current and zlema_prev >= vwap_prev:
            return 'SELL'
        
        return None
    
    def is_within_trading_session(self, timestamp) -> bool:
        """Check if timestamp is within defined trading session (IST)"""
        if not AppConfig.ENABLE_SESSION_FILTER:
            return True
        
        # Ensure timestamp is timezone-aware or treat as IST
        if hasattr(timestamp, 'hour'):
            hour = timestamp.hour
            minute = timestamp.minute
        else:
            return True  # If can't parse, allow signal
        
        # Convert to total minutes since midnight
        start_minutes = AppConfig.SESSION_START_HOUR * 60 + AppConfig.SESSION_START_MINUTE
        end_minutes = AppConfig.SESSION_END_HOUR * 60 + AppConfig.SESSION_END_MINUTE
        current_minutes = hour * 60 + minute
        
        # Handle session that crosses midnight
        if start_minutes > end_minutes:
            return current_minutes >= start_minutes or current_minutes <= end_minutes
        else:
            return start_minutes <= current_minutes <= end_minutes
    
 

    def is_signal_valid(self, symbol: str, signal_type: str, timestamp=None, for_historical: bool = False, 
                        current_price=None, vwap=None, zlema=None) -> bool:
        """Check if signal should be generated based on filtering rules with enhanced debugging"""
        
        logger.debug(f"Validating signal: {symbol} {signal_type}")
        
        # FIX: Remove session filter from historical signals
        # Historical signals should NEVER be filtered by session
        if for_historical:
            # Debug: Log historical signals
            time_str = timestamp.strftime('%H:%M:%S') if hasattr(timestamp, 'strftime') else str(timestamp)
            logger.info(f"HISTORICAL SIGNAL: {symbol} {signal_type} @ {time_str} (Session filter bypassed)")
            
            # Apply difference filter to historical signals if enabled
            if AppConfig.ENABLE_DIFFERENCE_FILTER and current_price is not None and vwap is not None and zlema is not None:
                # Calculate percentage difference
                zlema_vwap_diff = abs((zlema - vwap) / vwap) * 100
                
                # Check if difference exceeds threshold
                if zlema_vwap_diff > AppConfig.MAX_DIFFERENCE_PERCENTAGE:
                    logger.info(f"🚫 Historical signal FILTERED: {symbol} {signal_type} - Difference {zlema_vwap_diff:.3f}% exceeds threshold {AppConfig.MAX_DIFFERENCE_PERCENTAGE}%")
                    return False
            
            return True  # ✅ No session filter for historical
        
        # Debug: Check session filter - FIX: Add method existence check
        if timestamp and AppConfig.ENABLE_SESSION_FILTER:
            if hasattr(self, 'debug_session_filter'):
                self.debug_session_filter(timestamp)
            else:
                logger.warning("debug_session_filter method not found, skipping session filter debug")
            
            if not self.is_within_trading_session(timestamp):
                time_str = timestamp.strftime('%H:%M:%S') if hasattr(timestamp, 'strftime') else str(timestamp)
                logger.info(f"⏸️  Signal BLOCKED: {symbol} {signal_type} @ {time_str} (Outside trading session)")
                return False
        
        # Apply difference filter to real-time signals if enabled
        if AppConfig.ENABLE_DIFFERENCE_FILTER and current_price is not None and vwap is not None and zlema is not None:
            # Calculate percentage difference
            zlema_vwap_diff = abs((zlema - vwap) / vwap) * 100
            
            # Check if difference exceeds threshold
            if zlema_vwap_diff > AppConfig.MAX_DIFFERENCE_PERCENTAGE:
                time_str = timestamp.strftime('%H:%M:%S') if hasattr(timestamp, 'strftime') else str(timestamp)
                logger.info(f"🚫 Signal FILTERED: {symbol} {signal_type} @ {time_str} - Difference {zlema_vwap_diff:.3f}% exceeds threshold {AppConfig.MAX_DIFFERENCE_PERCENTAGE}%")
                return False
        
        if not AppConfig.FILTER_DUPLICATE_SIGNALS:
            logger.debug("Duplicate signal filtering disabled")
            return True
        
        current_time = datetime.now()
        
        # Check cooldown period
        if symbol in self.signal_cooldowns:
            time_since_last = current_time - self.signal_cooldowns[symbol]
            cooldown_minutes = AppConfig.SIGNAL_COOLDOWN_PERIODS
            
            if time_since_last < timedelta(minutes=cooldown_minutes):
                logger.debug(f"Signal blocked by cooldown: {time_since_last} < {cooldown_minutes} minutes")
                return False
        
        # Check if same signal type was recently generated
        if symbol in self.last_signals:
            if self.last_signals[symbol] == signal_type:
                logger.debug(f"Signal blocked: same type as last signal ({signal_type})")
                return False
        
        logger.debug(f"Signal validation passed for {symbol} {signal_type}")
        return True




    def get_historical_data(self, client, symbol: str, start_time: datetime, end_time: datetime = None) -> pd.DataFrame:
        """Get historical kline data between start_time and end_time"""
        try:
            if end_time is None:
                end_time = datetime.now()
            
            logger.info(f"Fetching historical data for {symbol} from {start_time} to {end_time}")
            
            # Convert to milliseconds for Binance API
            start_ms = int(start_time.timestamp() * 1000)
            end_ms = int(end_time.timestamp() * 1000)
            
            # Get historical klines
            if AppConfig.USE_FUTURES:
                klines = client.futures_historical_klines(
                    symbol=symbol,
                    interval=AppConfig.REALTIME_INTERVAL,
                    start_str=start_ms,
                    end_str=end_ms
                )
            else:
                klines = client.get_historical_klines(
                    symbol=symbol,
                    interval=AppConfig.REALTIME_INTERVAL,
                    start_str=start_ms,
                    end_str=end_ms
                )
            
            if not klines:
                logger.warning(f"No historical data found for {symbol}")
                return pd.DataFrame()
            
            # Convert to DataFrame
            df_data = []
            for kline in klines:
                df_data.append({
                    'timestamp': pd.to_datetime(kline[0], unit='ms'),
                    'open': float(kline[1]),
                    'high': float(kline[2]),
                    'low': float(kline[3]),
                    'close': float(kline[4]),
                    'volume': float(kline[5]),
                    'quote_volume': float(kline[7]),
                    'trades': int(kline[8])
                })
            
            df = pd.DataFrame(df_data)
            
            # Add IST datetime column
            df['datetime_ist'] = df['timestamp'] + timedelta(hours=5, minutes=30)
            
            # Convert timestamp to proper datetime for consistent handling
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df['datetime_ist'] = pd.to_datetime(df['datetime_ist'])
            
            logger.info(f"Retrieved {len(df)} historical candles for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Error fetching historical data for {symbol}: {e}")
            return pd.DataFrame()
    

    def calculate_indicators_for_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate indicators with strict data validation and enhanced debugging"""
        df_calc = df.copy()
        
        # Remove any duplicate timestamps
        if 'timestamp' in df_calc.columns:
            original_count = len(df_calc)
            df_calc = df_calc.drop_duplicates(subset=['timestamp'], keep='last')
            df_calc = df_calc.sort_values('timestamp').reset_index(drop=True)
            if original_count != len(df_calc):
                logger.info(f"Removed {original_count - len(df_calc)} duplicate timestamps")
        elif 'datetime_ist' in df_calc.columns:
            original_count = len(df_calc)
            df_calc = df_calc.drop_duplicates(subset=['datetime_ist'], keep='last')
            df_calc = df_calc.sort_values('datetime_ist').reset_index(drop=True)
            if original_count != len(df_calc):
                logger.info(f"Removed {original_count - len(df_calc)} duplicate timestamps")
        
        # Ensure datetime_ist exists and is consistent
        if 'timestamp' in df_calc.columns and 'datetime_ist' not in df_calc.columns:
            df_calc['datetime_ist'] = pd.to_datetime(df_calc['timestamp']) + pd.Timedelta(hours=5, minutes=30)
        
        # Calculate indicators
        logger.debug("Calculating VWAP...")
        df_calc['vwap'] = self.tech_indicators.calculate_vwap(df_calc)
        
        logger.debug("Calculating Zero Lag EMA...")
        df_calc['zlema'] = self.tech_indicators.calculate_zero_lag_ema(df_calc)
        
        # DEBUG: Log NaN counts
        vwap_nan_count = df_calc['vwap'].isna().sum()
        zlema_nan_count = df_calc['zlema'].isna().sum()
        logger.debug(f"NaN counts - VWAP: {vwap_nan_count}, ZLEMA: {zlema_nan_count}")
        
        return df_calc


    def generate_historical_signals(self, client, symbol: str, start_time: datetime, end_time: datetime = None) -> List[Dict]:
        """Generate historical signals from start_time to end_time"""
        
        # Get historical data
        df = self.get_historical_data(client, symbol, start_time, end_time)
        
        if df.empty or len(df) < AppConfig.MIN_PERIODS_FOR_SIGNALS:
            logger.warning(f"Insufficient historical data for {symbol}")
            return []
        
        historical_signals = []
        
        try:
            # Calculate indicators using TechnicalIndicators class
            df_calc = self.calculate_indicators_for_dataframe(df)
            
            # Debug information
            logger.info(f"Historical data for {symbol}: {len(df_calc)} candles from {df_calc['datetime_ist'].min()} to {df_calc['datetime_ist'].max()}")
            
            # Generate signals for each candle (starting from index 1)
            for i in range(1, len(df_calc)):
                # Get current and previous values
                current_price = df_calc['close'].iloc[i]
                vwap_current = df_calc['vwap'].iloc[i]
                vwap_prev = df_calc['vwap'].iloc[i-1]
                zlema_current = df_calc['zlema'].iloc[i]
                zlema_prev = df_calc['zlema'].iloc[i-1]
                timestamp = df_calc['datetime_ist'].iloc[i]
                
                # Skip if any values are NaN
                if any(pd.isna([vwap_current, vwap_prev, zlema_current, zlema_prev])):
                    continue
                
                # Detect crossover
                signal_type = self.detect_crossover_signal(
                    vwap_current, vwap_prev, zlema_current, zlema_prev
                )
                
                if signal_type is None:
                    continue
                
                # Calculate percentage difference for display
                zlema_vwap_diff = abs((zlema_current - vwap_current) / vwap_current) * 100
                
                # Check if signal is valid (includes session filter for historical and difference filter)
                if not self.is_signal_valid(symbol, signal_type, timestamp, for_historical=True,
                                        current_price=current_price, 
                                        vwap=vwap_current, 
                                        zlema=zlema_current):
                    continue
                
                # Create signal data
                signal_data = {
                    'timestamp': timestamp.isoformat() if hasattr(timestamp, 'isoformat') else str(timestamp),
                    'symbol': symbol,
                    'signal_type': SignalConfig.SIGNAL_TYPES[signal_type],
                    'raw_signal': signal_type,
                    'current_price': float(current_price),
                    'vwap': float(vwap_current),
                    'zero_lag_ema': float(zlema_current),
                    'percentage_diff': float(zlema_vwap_diff),
                    'market_type': AppConfig.get_market_type_name()
                }
                
                historical_signals.append(signal_data)
                
                # Debug output for first few signals
                if len(historical_signals) <= 3:
                    logger.info(f"Signal #{len(historical_signals)}: {signal_type} at {timestamp.strftime('%H:%M:%S')} - VWAP: {vwap_current:.4f}, ZLEMA: {zlema_current:.4f}")
                
                # Log historical signal if enabled
                if AppConfig.SAVE_SIGNALS_TO_FILE and self.signals_file:
                    self.log_signal_to_file(signal_data)
            
            logger.info(f"Generated {len(historical_signals)} historical signals for {symbol}")
            return historical_signals
            
        except Exception as e:
            logger.error(f"Error generating historical signals for {symbol}: {e}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return []



    def backfill_missed_signals(self, client, symbols: List[str], start_time: datetime, signal_callback=None) -> Dict[str, List[Dict]]:
        """Backfill missed signals for multiple symbols from start_time to now"""
        
        logger.info(f"Starting historical signal backfill from {start_time}")
        
        all_historical_signals = {}
        
        for symbol in symbols:
            logger.info(f"Backfilling signals for {symbol}")
            
            # Generate historical signals for this symbol
            historical_signals = self.generate_historical_signals(client, symbol, start_time)
            all_historical_signals[symbol] = historical_signals
            
            # Process each historical signal through callback if provided
            if signal_callback and historical_signals:
                for signal_data in historical_signals:
                    try:
                        signal_callback(signal_data)
                    except Exception as e:
                        logger.error(f"Error processing historical signal callback: {e}")
        
        total_signals = sum(len(signals) for signals in all_historical_signals.values())
        logger.info(f"Historical backfill completed: {total_signals} total signals generated")
        
        return all_historical_signals
    
# signals/realtime_signal_generator.py - FIXED INDEX CHECKING

    def detect_crossover_from_dataframe(self, df: pd.DataFrame, check_index: int = None) -> Optional[str]:
        """Detect crossover with strict NaN checking and enhanced debugging"""
        
        if check_index is None:
            check_index = len(df) - 1
        
        # FIX: Remove the invalid check for negative indices
        # Instead, check if we have enough data for crossover detection
        if len(df) < 2:
            logger.warning(f"Dataframe has only {len(df)} rows, need at least 2 for crossover")
            return None
        
        # For negative indices, convert to positive for validation
        if check_index < 0:
            positive_index = len(df) + check_index
            if positive_index < 0:
                logger.warning(f"Index {check_index} is out of bounds (positive: {positive_index})")
                return None
            # Check if we have a previous row (need at least index 1 for previous)
            if positive_index < 1:
                logger.warning(f"Index {check_index} (positive: {positive_index}) has no previous row")
                return None
        else:
            # For positive indices, check bounds and previous row
            if check_index >= len(df):
                logger.warning(f"Index {check_index} is out of bounds (length: {len(df)})")
                return None
            if check_index < 1:
                logger.warning(f"Index {check_index} has no previous row")
                return None
        
        try:
            # Get values using the original index (works for both positive and negative)
            vwap_current = df['vwap'].iloc[check_index]
            vwap_prev = df['vwap'].iloc[check_index - 1]
            zlema_current = df['zlema'].iloc[check_index]
            zlema_prev = df['zlema'].iloc[check_index - 1]
            
            # DEBUG: Log the values being compared
            logger.debug(f"Crossover check - Current: VWAP={vwap_current}, ZLEMA={zlema_current}")
            logger.debug(f"Crossover check - Previous: VWAP={vwap_prev}, ZLEMA={zlema_prev}")
            
            # STRICT NaN check
            if pd.isna(vwap_current) or pd.isna(vwap_prev) or pd.isna(zlema_current) or pd.isna(zlema_prev):
                logger.warning(f"NaN values detected in crossover detection")
                return None
            
            # Additional check: values should be reasonable (not zero or extreme)
            if any(v <= 0 for v in [vwap_current, vwap_prev, zlema_current, zlema_prev]):
                logger.warning(f"Non-positive values detected in crossover detection")
                return None
            
            # Crossover detection with explicit comparison
            buy_signal = zlema_current > vwap_current and zlema_prev <= vwap_prev
            sell_signal = zlema_current < vwap_current and zlema_prev >= vwap_prev
            
            if buy_signal:
                logger.debug("BUY crossover detected: ZLEMA crossed above VWAP")
                return 'BUY'
            elif sell_signal:
                logger.debug("SELL crossover detected: ZLEMA crossed below VWAP")
                return 'SELL'
            else:
                logger.debug("No crossover detected")
                return None
                
        except (IndexError, KeyError) as e:
            logger.error(f"Error at index {check_index}: {e}")
            return None

    # In realtime_signal_generator.py, modify process_symbol_data method:

    def process_symbol_data(self, symbol: str, df: pd.DataFrame) -> Optional[Dict]:
        """Process symbol data - use completed candles only"""
        
        # Ensure we have enough data
        if len(df) < AppConfig.MIN_PERIODS_FOR_SIGNALS:
            logger.debug(f"{symbol}: Insufficient data for signal processing: {len(df)} candles")   
            return None
        
        try:
            logger.info(f"🔍 {symbol}: Processing DataFrame with {len(df)} rows for signal generation")
            
            # Calculate indicators with consistent sorting
            df_calc = self.calculate_indicators_for_dataframe(df)
            
            # Need at least 2 candles for crossover
            if len(df_calc) < 2:
                logger.debug(f"{symbol}: Insufficient data for crossover: {len(df_calc)} candles")
                return None
            
            # CRITICAL: Check if last candle is complete
            if 'close_time' in df_calc.columns:
                last_close_time = df_calc['close_time'].iloc[-1]
                # Use naive UTC for comparison
                current_time = pd.Timestamp.utcnow().tz_localize(None)
                
                # If last candle isn't closed yet, check previous candle
                if last_close_time > current_time:
                    logger.debug(f"{symbol}: Last candle not closed yet (close: {last_close_time}, now: {current_time})")
                    if len(df_calc) < 3:
                        logger.debug(f"{symbol}: Insufficient data for previous candle")
                        return None
                    check_index = -2  # Use second-to-last candle
                    logger.info(f"{symbol}: Using previous candle at index {check_index}")
                else:
                    check_index = -1  # Last candle is complete
                    logger.info(f"{symbol}: Using last candle at index {check_index}")
            else:
                # If no close_time, assume we want last completed candle
                check_index = -2 if len(df_calc) >= 3 else -1
                logger.info(f"{symbol}: No close_time, using candle at index {check_index}")
            
            # Detect crossover
            signal_type = self.detect_crossover_from_dataframe(df_calc, check_index=check_index)
            
            if signal_type is None:
                logger.debug(f"{symbol}: No crossover detected at index {check_index}")
                return None
            
            # Get timestamp for validation
            timestamp = df_calc['datetime_ist'].iloc[check_index]
            
            # Get values at the check_index
            current_price = df_calc['close'].iloc[check_index]
            vwap_current = df_calc['vwap'].iloc[check_index]
            zlema_current = df_calc['zlema'].iloc[check_index]
            
            # Calculate percentage difference
            zlema_vwap_diff = abs((zlema_current - vwap_current) / vwap_current) * 100
            
            # Validate signal
            if not self.is_signal_valid(symbol, signal_type, timestamp, 
                                    current_price=current_price, 
                                    vwap=vwap_current, 
                                    zlema=zlema_current):
                logger.debug(f"{symbol}: Signal validation failed")
                return None
            
            # Create signal data
            signal_data = {
                'timestamp': timestamp,
                'symbol': symbol,
                'signal_type': SignalConfig.SIGNAL_TYPES[signal_type],
                'raw_signal': signal_type,
                'current_price': current_price,
                'vwap': vwap_current,
                'zero_lag_ema': zlema_current,
                'percentage_diff': zlema_vwap_diff,
                'market_type': AppConfig.get_market_type_name()
            }
            
            # Update tracking
            self.last_signals[symbol] = signal_type
            self.signal_cooldowns[symbol] = datetime.now()
            self.signal_counts[symbol] = self.signal_counts.get(symbol, 0) + 1
            
            # Log signal
            if AppConfig.SAVE_SIGNALS_TO_FILE and self.signals_file:
                self.log_signal_to_file(signal_data)
            
            logger.info(f"✅ NEW SIGNAL DETECTED: {symbol} {signal_type} at {timestamp.strftime('%H:%M:%S')}")
            
            return signal_data
            
        except Exception as e:
            logger.error(f"Error processing {symbol}: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None



    def log_signal_to_file(self, signal_data: Dict):
        """Log signal to CSV file"""
        try:
            with open(self.signals_file, 'a', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([
                    signal_data['timestamp'].strftime('%Y-%m-%d %H:%M:%S') if hasattr(signal_data['timestamp'], 'strftime') else signal_data['timestamp'],
                    signal_data['symbol'],
                    signal_data['signal_type'],
                    signal_data['current_price'],
                    signal_data['vwap'],
                    signal_data['zero_lag_ema'],
                    signal_data['percentage_diff'],
                    signal_data['market_type']
                ])
        except Exception as e:
            logger.error(f"Error logging signal: {e}")
    
    def print_signal(self, signal_data: Dict):
        """Print signal to console in a formatted way"""
        if not AppConfig.PRINT_SIGNALS:
            return
        
        signal_type = signal_data['signal_type']
        symbol = signal_data['symbol']
        price = signal_data['current_price']
        percentage_diff = signal_data['percentage_diff']
        
        # Choose emoji based on signal type
        if signal_type == 'UPSIDE':
            emoji = "🟢📈"
            direction = "BUY"
        elif signal_type == 'DOWNSIDE':
            emoji = "🔴📉"
            direction = "SELL"
        else:
            emoji = "⚪"
            direction = "NEUTRAL"
        
        timestamp = signal_data['timestamp']
        timestamp_str = timestamp.strftime('%H:%M:%S') if hasattr(timestamp, 'strftime') else str(timestamp)
        
        print(f"\n{emoji} SIGNAL DETECTED {emoji}")
        print(f"Time: {timestamp_str}")
        print(f"Symbol: {symbol}")
        print(f"Direction: {direction} ({signal_type})")
        print(f"Price: ${price:.4f}")
        print(f"VWAP: ${signal_data['vwap']:.4f}")
        print(f"ZL EMA: ${signal_data['zero_lag_ema']:.4f}")
        print(f"Difference: {percentage_diff:.3f}%")
        print("-" * 40)
    
    def get_signal_statistics(self) -> Dict:
        """Get statistics about generated signals"""
        total_signals = sum(self.signal_counts.values())
        
        stats = {
            'total_signals': total_signals,
            'signals_per_symbol': dict(self.signal_counts),
            'last_signals': dict(self.last_signals),
            'active_symbols': len(self.signal_counts),
            'signals_file': self.signals_file
        }
        
        return stats
    
    def reset_signal_tracking(self):
        """Reset signal tracking (useful for testing)"""
        self.last_signals.clear()
        self.signal_cooldowns.clear()
        self.signal_counts.clear()
        logger.info("Signal tracking reset")

    def reset_realtime_tracking(self):
        """FIX #5: Complete tracking reset after backfill"""
        # Clear ALL tracking to match old system
        if hasattr(self, '_generated_signals'):
            delattr(self, '_generated_signals')
        
        # FIX #5: ALSO clear these to prevent first signals from being blocked
        self.last_signals.clear()
        self.signal_cooldowns.clear()
        
        # Don't clear signal_counts (for statistics)
        logger.info("✅ Real-time signal tracking reset - ready for live signals")


class SignalProcessor:
    """Process and route signals to various outputs"""
    
    def __init__(self):
        # <<< ADD: Initialize the running flag >>>
        self.running = True
        self.signal_generator = RealTimeSignalGenerator()
        self.signal_handlers = []
        
        self.telegram_notifier = None
        if AppConfig.TELEGRAM_ENABLED:
            from notifications.telegram_notifier import TelegramNotifier
            self.telegram_notifier = TelegramNotifier()
            # Add as signal handler
            self.add_signal_handler(self._telegram_signal_handler)
            logger.info("Telegram notifications enabled")
    
    # <<< ADD: New stop method >>>
    def stop(self):
        """Stop the signal processor from generating new notifications."""
        logger.info("🛑 SignalProcessor stop command received. Halting new signal notifications.")
        self.running = False

    def _telegram_signal_handler(self, signal_data: Dict):
        """Handler for sending signals to Telegram"""
        # <<< ADD: Final check before sending to Telegram >>>
        if not self.running:
            logger.info("SignalProcessor is stopped, ignoring Telegram notification.")
            return
            
        if self.telegram_notifier:
            self.telegram_notifier.send_signal(signal_data)


    def add_signal_handler(self, handler):
        """Add a custom signal handler function"""
        self.signal_handlers.append(handler)
    
    # <<< MODIFY: Add stop check to backfill_historical_signals >>>
    def backfill_historical_signals(self, client, symbols: List[str], start_time: datetime):
        """Backfill historical signals and route through handlers"""
        def historical_signal_callback(signal_data):
            # <<< ADD: Check if stopped before routing historical signals >>>
            if not self.running:
                logger.info("SignalProcessor stopped, interrupting historical signal routing.")
                return False # Return False to signal interruption
            
            # Route historical signals through all handlers
            for handler in self.signal_handlers:
                try:
                    handler(signal_data)
                except Exception as e:
                    logger.error(f"Error in historical signal handler: {e}")
            return True # Return True to continue

        # Generate and process historical signals
        # The backfill_missed_signals method itself doesn't need a change if we use the callback's return value
        # However, to be safe, we can add a check here too.
        all_signals = {}
        for symbol in symbols:
            if not self.running:
                logger.info("🛑 Backfilling interrupted by stop command.")
                break
            # Use the original backfill method from the generator
            signals = self.signal_generator.backfill_missed_signals(
                client, [symbol], start_time, historical_signal_callback
            )
            all_signals.update(signals)
        
        return all_signals
    
    # <<< MODIFY: Add stop check to process_signal_callback >>>
    def process_signal_callback(self, symbol: str, df: pd.DataFrame):
        """Callback function for processing signals from data collector"""
        # <<< ADD: Check if stopped at the very beginning >>>
        if not self.running:
            logger.info(f"SignalProcessor is stopped, ignoring signal for {symbol}.")
            return

        signal_data = self.signal_generator.process_symbol_data(symbol, df)
        
        if signal_data:
            # Print signal to console
            self.signal_generator.print_signal(signal_data)
            
            # Route to custom handlers
            for handler in self.signal_handlers:
                try:
                    handler(signal_data)
                except Exception as e:
                    logger.error(f"Error in signal handler: {e}")
    
    def process_price_update_callback(self, symbol: str, candle_data: Dict):
        """Callback function for price updates"""
        if AppConfig.PRINT_PRICE_UPDATES and not AppConfig.LOG_SIGNALS_ONLY:
            timestamp = candle_data.get('timestamp', datetime.now())
            price = candle_data['close']
            
            print(f"[{timestamp.strftime('%H:%M:%S')}] {symbol}: ${price:.4f}")
    
    def get_statistics(self):
        """Get signal generation statistics"""
        return self.signal_generator.get_signal_statistics()

# signals/realtime_signal_generator.py - ADD MISSING METHOD

    def debug_session_filter(self, timestamp):
        """Debug session filter with detailed logging"""
        if not AppConfig.ENABLE_SESSION_FILTER:
            logger.info("Session filter disabled - all signals allowed")
            return True
        
        # Ensure timestamp is timezone-aware or treat as IST
        if hasattr(timestamp, 'hour'):
            # CRITICAL FIX: Convert UTC timestamp to IST (UTC+5:30)
            timestamp_ist = timestamp + timedelta(hours=5, minutes=30)
            hour = timestamp_ist.hour
            minute = timestamp_ist.minute
            time_str = timestamp_ist.strftime('%H:%M:%S')
        else:
            logger.warning(f"Cannot parse timestamp: {timestamp}")
            return True
        
        # Convert to total minutes since midnight
        start_minutes = AppConfig.SESSION_START_HOUR * 60 + AppConfig.SESSION_START_MINUTE
        end_minutes = AppConfig.SESSION_END_HOUR * 60 + AppConfig.SESSION_END_MINUTE
        current_minutes = hour * 60 + minute
        
        # Handle session that crosses midnight
        in_session = False
        if start_minutes > end_minutes:
            in_session = current_minutes >= start_minutes or current_minutes <= end_minutes
        else:
            in_session = start_minutes <= current_minutes <= end_minutes
        
        status = "IN SESSION" if in_session else "OUTSIDE SESSION"
        
        logger.info(f"Session Filter Debug:")
        logger.info(f"  Time: {time_str} IST ({current_minutes} minutes)")
        logger.info(f"  Session: {start_minutes//60:02d}:{start_minutes%60:02d} - {end_minutes//60:02d}:{end_minutes%60:02d}")
        logger.info(f"  Status: {status}")
        
        return in_session

    def test_session_filter(self):
        """Test session filter with current time"""
        now = datetime.now()
        is_allowed = self.is_within_trading_session(now)
        
        print("\n" + "="*60)
        print("🧪 SESSION FILTER TEST")
        print("="*60)
        print(f"Current Time: {now.strftime('%H:%M:%S')} IST")
        print(f"Session Start: {AppConfig.SESSION_START_HOUR:02d}:{AppConfig.SESSION_START_MINUTE:02d}")
        print(f"Session End: {AppConfig.SESSION_END_HOUR:02d}:{AppConfig.SESSION_END_MINUTE:02d}")
        print(f"Status: {'✅ SIGNALS ALLOWED' if is_allowed else '⏸️  SIGNALS PAUSED'}")
        print("="*60 + "\n")
        
        return is_allowed