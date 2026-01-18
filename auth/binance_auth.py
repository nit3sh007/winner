# auth/binance_auth.py (FUTURES ONLY)
import os
import time
import logging
from binance.client import Client
from binance.exceptions import BinanceAPIException
from dotenv import load_dotenv

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

class BinanceAuth:
    def __init__(self):
        """Initialize Binance Futures authentication credentials"""
        self.api_key = os.getenv('BINANCE_API_KEY')
        self.api_secret = os.getenv('BINANCE_API_SECRET')
        self.testnet = os.getenv('BINANCE_TESTNET', 'True').lower() == 'true'
        
        # Debug prints
        logger.info(f"🔑 API Key loaded: {bool(self.api_key)}")
        logger.info(f"🔐 API Secret loaded: {bool(self.api_secret)}")
        logger.info(f"🧪 Testnet mode: {self.testnet}")
        logger.info(f"📈 Market type: FUTURES ONLY")
        
        if self.api_key:
            logger.info(f"🔑 API Key (first 4 chars): {self.api_key[:4]}...")
        
        # Validate credentials exist
        if not self.api_key or not self.api_secret:
            raise ValueError("Missing Binance API credentials in environment variables")
            
        self.client = None
        self.time_offset = 0
    
    def _sync_time_offset(self):
        """Synchronize time offset with Binance Futures server"""
        try:
            # Get futures server time
            server_time = self.client.futures_time()
            server_timestamp = server_time['serverTime']
            
            # Get local time in milliseconds
            local_timestamp = int(time.time() * 1000)
            
            # Calculate offset (server time - local time)
            self.time_offset = server_timestamp - local_timestamp
            
            logger.info(f"⏰ Futures time offset calculated: {self.time_offset}ms")
            
            # Apply the offset to the client for all future requests
            self.client.timestamp_offset = self.time_offset
            logger.info(f"✅ Time offset applied to client: {self.time_offset}ms")
            
        except Exception as e:
            logger.warning(f"⚠️ Could not sync time offset: {e}")
            # Try to set a conservative offset
            self.client.timestamp_offset = -2000  # 2 seconds behind
            logger.info("🔧 Applied conservative time offset: -2000ms")
    
    def authenticate(self):
        """
        Authenticate with Binance Futures API
        Returns: Binance client object configured for futures
        """
        try:
            # Create client
            self.client = Client(
                api_key=self.api_key,
                api_secret=self.api_secret,
                testnet=self.testnet
            )
            
            # Sync time offset for futures
            self._sync_time_offset()
            
            # Test connection with futures server time
            server_time = self.client.futures_time()
            logger.info(f"✅ Successfully connected to Binance Futures {'Testnet' if self.testnet else 'Mainnet'}")
            logger.info(f"🕐 Futures server time: {server_time}")
            
            return self.client
                
        except BinanceAPIException as e:
            logger.error(f"❌ Binance Futures API Error: {e.message} (Code: {e.code})")
            if e.code == -2015:
                logger.error("💡 Solution: Enable 'Futures Trading' permission in your API settings!")
            raise
        except Exception as e:
            logger.error(f"❌ Futures authentication failed: {str(e)}")
            raise
    
    def get_account_info(self):
        """Get futures account information to verify connection"""
        if not self.client:
            self.authenticate()
        try:
            return self.client.futures_account()
        except BinanceAPIException as e:
            if e.code == -2015:
                logger.error("💡 Please enable 'Futures Trading' permission in your API key settings")
            raise
if __name__ == "__main__":
    try:
        # Create and test the authentication
        auth = BinanceAuth()
        client = auth.authenticate()
        
        # Test getting account info
        account_info = auth.get_account_info()
        logger.info("🎉 Authentication successful!")
        logger.info(f"📊 Account type: {account_info.get('accountType', 'Unknown')}")
        
    except Exception as e:
        logger.error(f"❌ Authentication failed: {e}")