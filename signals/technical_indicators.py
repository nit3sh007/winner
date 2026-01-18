# signals/technical_indicators.py
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.io as pio
import os
import webbrowser
from datetime import datetime
import logging

# Import configuration
from app_config import AppConfig

logger = logging.getLogger(__name__)

class TechnicalIndicators:
    """Technical Indicators Calculator - VWAP and Zero Lag EMA"""
    
    def __init__(self, zero_lag_length=None, zl_band_multiplier=None):
        # Use config values if not provided
        self.zero_lag_length = zero_lag_length or AppConfig.ZERO_LAG_LENGTH
        self.zl_band_multiplier = zl_band_multiplier or AppConfig.ZL_BAND_MULTIPLIER
        pio.renderers.default = "browser"
        
        logger.info(f"Technical Indicators initialized with ZL Length: {self.zero_lag_length}, ZL Multiplier: {self.zl_band_multiplier}")
    
    def calculate_ema(self, series, length):
        """Calculate Exponential Moving Average"""
        return series.ewm(span=length, adjust=False).mean()
    
# In technical_indicators.py, modify calculate_vwap method:

    def calculate_vwap(self, df):
        """Calculate VWAP starting from 5:30 AM each day"""
        df_copy = df.copy()
        
        # Calculate typical price (H+L+C)/3
        df_copy['typical_price'] = (df_copy['high'] + df_copy['low'] + df_copy['close']) / 3
        
        # Create a session identifier: each day starts at 5:30 AM
        # If time is before 5:30 AM, it belongs to the previous day's session
        df_copy['date'] = pd.to_datetime(df_copy['datetime_ist']).dt.date
        df_copy['time'] = pd.to_datetime(df_copy['datetime_ist']).dt.time
        
        # Create a session key: for rows before 5:30 AM, use previous day, else current day
        session_start_time = pd.to_datetime('05:30:00').time()
        df_copy['session_date'] = df_copy.apply(
            lambda row: row['date'] if row['time'] >= session_start_time else row['date'] - pd.Timedelta(days=1),
            axis=1
        )
        
        # Calculate VWAP for each session
        vwap_list = []
        for session_date, group in df_copy.groupby('session_date'):
            group = group.copy()
            group['volume_price'] = group['typical_price'] * group['volume']
            
            # Ensure proper cumsum with no NaN propagation
            group['cumulative_volume_price'] = group['volume_price'].fillna(0).cumsum()
            group['cumulative_volume'] = group['volume'].fillna(0).cumsum()
            
            # Avoid division by zero
            group['vwap'] = np.where(
                group['cumulative_volume'] > 0,
                group['cumulative_volume_price'] / group['cumulative_volume'],
                group['typical_price']  # Fallback to typical price if no volume
            )
            
            vwap_list.append(group)
        
        # Combine all sessions
        result_df = pd.concat(vwap_list).sort_values('datetime_ist').reset_index(drop=True)
        
        return result_df['vwap']


    def calculate_zero_lag_ema(self, df):
        """Calculate Zero Lag EMA"""
        # Zero Lag calculations
        src = df['close']
        zl_lag = int((self.zero_lag_length - 1) / 2)
        
        # Create lagged source (src - src[zl_lag])
        src_lagged = src - src.shift(zl_lag)
        
        # Zero Lag EMA: EMA(src + (src - src[zl_lag]), zl_length)
        zlema_input = src + src_lagged
        zlema = self.calculate_ema(zlema_input, self.zero_lag_length)
        
        return zlema
    
    def calculate_crossover_signals(self, vwap, zlema):
        """Calculate crossover signals between VWAP and Zero Lag EMA"""
        
        # Initialize signal arrays
        buy_signals = pd.Series(False, index=vwap.index)
        sell_signals = pd.Series(False, index=vwap.index)
        
        # Calculate crossovers
        for i in range(1, len(vwap)):
            # Skip if either value is NaN
            if pd.isna(vwap.iloc[i]) or pd.isna(zlema.iloc[i]) or pd.isna(vwap.iloc[i-1]) or pd.isna(zlema.iloc[i-1]):
                continue
                
            # Buy signal: Zero Lag EMA crosses above VWAP
            if (zlema.iloc[i] > vwap.iloc[i] and zlema.iloc[i-1] <= vwap.iloc[i-1]):
                buy_signals.iloc[i] = True
                
            # Sell signal: Zero Lag EMA crosses below VWAP  
            elif (zlema.iloc[i] < vwap.iloc[i] and zlema.iloc[i-1] >= vwap.iloc[i-1]):
                sell_signals.iloc[i] = True
        
        return buy_signals, sell_signals
    
    def analyze_data(self, df, symbol):
        """Analyze data and generate signals"""
        logger.info(f"Analyzing {symbol} with Zero Lag Length: {self.zero_lag_length}")
        
        # Convert datetime column
        df['timestamp'] = pd.to_datetime(df['datetime_ist'])
        
        # Calculate indicators
        df = df.copy()
        df['vwap'] = self.calculate_vwap(df)
        df['zlema'] = self.calculate_zero_lag_ema(df)
        
        # Calculate crossover signals
        buy_signals, sell_signals = self.calculate_crossover_signals(df['vwap'], df['zlema'])
        df['buy_signals'] = buy_signals
        df['sell_signals'] = sell_signals
        
        # Create chart
        fig = self.create_chart(df, symbol)
        
        # Print analysis
        analysis_results = self.get_analysis_results(df, symbol)
        
        return fig, df, analysis_results
    
    def create_chart(self, df, symbol):
        """Create combined VWAP + Zero Lag EMA chart with crossover signals"""
        
        # Create single plot
        fig = go.Figure()
        
        # Add candlestick chart
        fig.add_trace(
            go.Candlestick(
                x=df['timestamp'],
                open=df['open'],
                high=df['high'],
                low=df['low'],
                close=df['close'],
                name=symbol,
                increasing_line_color='#00ff88',
                decreasing_line_color='#ff4444'
            )
        )
        
        # Add VWAP line
        fig.add_trace(
            go.Scatter(
                x=df['timestamp'],
                y=df['vwap'],
                name='VWAP',
                line=dict(color='#ffaa00', width=2),
                opacity=0.8
            )
        )
        
        # Add Zero Lag EMA line
        fig.add_trace(
            go.Scatter(
                x=df['timestamp'],
                y=df['zlema'],
                name='Zero Lag EMA',
                line=dict(color='#0066ff', width=2),
                opacity=0.8
            )
        )
        
        # Add Buy signals
        buy_signals_df = df[df['buy_signals']]
        if not buy_signals_df.empty:
            fig.add_trace(
                go.Scatter(
                    x=buy_signals_df['timestamp'],
                    y=buy_signals_df['close'],
                    mode='markers',
                    name='Buy Signal',
                    marker=dict(
                        symbol='triangle-up',
                        size=15,
                        color='#00ff00',
                        line=dict(width=2, color='#ffffff')
                    )
                )
            )
        
        # Add Sell signals
        sell_signals_df = df[df['sell_signals']]
        if not sell_signals_df.empty:
            fig.add_trace(
                go.Scatter(
                    x=sell_signals_df['timestamp'],
                    y=sell_signals_df['close'],
                    mode='markers',
                    name='Sell Signal',
                    marker=dict(
                        symbol='triangle-down',
                        size=15,
                        color='#ff0000',
                        line=dict(width=2, color='#ffffff')
                    )
                )
            )
        
        # Update layout with interval from config
        interval_display = AppConfig.REALTIME_INTERVAL.upper()
        fig.update_layout(
            title=f'{symbol} - VWAP + Zero Lag EMA Strategy ({interval_display} Data)',
            height=700,
            template='plotly_dark',
            font=dict(color='white'),
            plot_bgcolor='#0f0f0f',
            paper_bgcolor='#1a1a1a',
            xaxis_rangeslider_visible=False,
            xaxis_title="Time (IST)",
            yaxis_title="Price (USDT)",
            legend=dict(
                yanchor="top",
                y=0.99,
                xanchor="left",
                x=0.01
            )
        )
        
        # Update grid colors
        fig.update_xaxes(gridcolor='#333')
        fig.update_yaxes(gridcolor='#333')
        
        return fig
    
    def get_analysis_results(self, df, symbol):
        """Get strategy analysis results as dictionary"""
        
        # Get latest values
        latest_close = df['close'].iloc[-1]
        latest_vwap = df['vwap'].iloc[-1]
        latest_zlema = df['zlema'].iloc[-1]
        
        # Count signals
        total_buy_signals = df['buy_signals'].sum()
        total_sell_signals = df['sell_signals'].sum()
        recent_buy_signals = df['buy_signals'].tail(50).sum()
        recent_sell_signals = df['sell_signals'].tail(50).sum()
        
        # Calculate positions
        price_vs_vwap = ((latest_close - latest_vwap) / latest_vwap) * 100
        zlema_vs_vwap = ((latest_zlema - latest_vwap) / latest_vwap) * 100
        
        # Determine current signal
        current_signal = "BULLISH" if latest_zlema > latest_vwap else "BEARISH"
        signal_emoji = "🟢" if latest_zlema > latest_vwap else "🔴"
        
        analysis_results = {
            'symbol': symbol,
            'latest_close': latest_close,
            'latest_vwap': latest_vwap,
            'latest_zlema': latest_zlema,
            'price_vs_vwap': price_vs_vwap,
            'zlema_vs_vwap': zlema_vs_vwap,
            'current_signal': current_signal,
            'signal_emoji': signal_emoji,
            'total_buy_signals': total_buy_signals,
            'total_sell_signals': total_sell_signals,
            'recent_buy_signals': recent_buy_signals,
            'recent_sell_signals': recent_sell_signals,
            'zero_lag_length': self.zero_lag_length,
            'zl_band_multiplier': self.zl_band_multiplier,
            'market_type': AppConfig.get_market_type_name(),
            'interval': AppConfig.REALTIME_INTERVAL
        }
        
        return analysis_results
    
    def print_analysis(self, analysis_results):
        """Print formatted analysis results"""
        results = analysis_results
        
        print(f"\n📊 {results['symbol']} STRATEGY ANALYSIS:")
        print("=" * 50)
        print(f"   Current Price: ${results['latest_close']:.4f}")
        print(f"   Current VWAP: ${results['latest_vwap']:.4f}")
        print(f"   Current ZL EMA: ${results['latest_zlema']:.4f}")
        
        print(f"\n📈 Current Positions:")
        print(f"   Price vs VWAP: {results['price_vs_vwap']:+.2f}%")
        print(f"   ZL EMA vs VWAP: {results['zlema_vs_vwap']:+.2f}%")
        print(f"   Current Signal: {results['signal_emoji']} {results['current_signal']} (ZL EMA vs VWAP)")
        
        print(f"\n📋 Signal Statistics:")
        print(f"   Total Buy Signals: {results['total_buy_signals']}")
        print(f"   Total Sell Signals: {results['total_sell_signals']}")
        print(f"   Recent Buy Signals (last 50): {results['recent_buy_signals']}")
        print(f"   Recent Sell Signals (last 50): {results['recent_sell_signals']}")
        
        print(f"\n⚙️ Strategy Parameters:")
        print(f"   Market Type: {results['market_type']}")
        print(f"   Interval: {results['interval']}")
        print(f"   Zero Lag Length: {results['zero_lag_length']}")
        print(f"   ZL Band Multiplier: {results['zl_band_multiplier']}")
    
    def save_chart_as_html(self, fig, symbol, interval=None):
        """Save chart as HTML file and open in browser"""
        try:
            interval = interval or AppConfig.REALTIME_INTERVAL
            filename = f"strategy_chart_{symbol}_{interval}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
            fig.write_html(filename)
            logger.info(f"Chart saved as {filename}")
            
            # Open in browser if configured
            if AppConfig.OPEN_CHARTS:
                full_path = os.path.abspath(filename)
                webbrowser.open(f'file://{full_path}')
                logger.info(f"Opening chart in browser...")
            
            return filename
        except Exception as e:
            logger.error(f"Error saving chart: {e}")
            return None
    
    def display_chart(self, fig, symbol, interval=None):
        """Display chart using multiple methods"""
        try:
            # Try to show chart directly
            fig.show()
            logger.info("Chart displayed successfully")
        except Exception as e:
            logger.warning(f"Direct chart display failed: {e}")
        
        # Save as HTML if configured
        if AppConfig.SAVE_CHARTS:
            return self.save_chart_as_html(fig, symbol, interval)
        
        return None