#!/usr/bin/env python3
"""
Test what the API endpoints are actually returning
Run this while your system is running
"""

import requests
import json

def test_api_endpoints():
    base_url = "http://127.0.0.1:5000"
    
    print("="*70)
    print("TESTING API ENDPOINTS")
    print("="*70)
    
    # Test 1: General status
    print("\n1️⃣ Testing /api/status")
    print("-" * 70)
    try:
        response = requests.get(f"{base_url}/api/status")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Status: {response.status_code}")
            print(f"📊 Response:")
            print(json.dumps(data, indent=2))
            
            # Check trading engine
            if 'trading_engine' in data:
                engine = data['trading_engine']
                if engine:
                    print(f"\n🔍 Trading Engine Data:")
                    print(f"   Running: {engine.get('running', 'N/A')}")
                    print(f"   Balance: {engine.get('balance', 'N/A')}")
                    print(f"   Positions: {engine.get('positions_count', 'N/A')}")
                    print(f"   Slot Status: {engine.get('slot_status', 'N/A')}")
                else:
                    print(f"\n⚠️ trading_engine is None")
            else:
                print(f"\n⚠️ No trading_engine key in response")
        else:
            print(f"❌ Status: {response.status_code}")
            print(f"Response: {response.text}")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    # Test 2: Trading engine detailed status
    print("\n\n2️⃣ Testing /api/trading/engine/status")
    print("-" * 70)
    try:
        response = requests.get(f"{base_url}/api/trading/engine/status")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Status: {response.status_code}")
            print(f"📊 Response:")
            print(json.dumps(data, indent=2))
            
            # Check key fields
            print(f"\n🔍 Key Fields:")
            print(f"   Running: {data.get('running', 'N/A')}")
            print(f"   Start Time: {data.get('start_time', 'N/A')}")
            
            if 'account' in data:
                balance = data['account'].get('balance', {})
                print(f"   Balance: {balance.get('current_balance', 'N/A')}")
            
            if 'slot_allocation' in data:
                slots = data['slot_allocation']
                print(f"   Slots: {slots}")
                
        else:
            print(f"❌ Status: {response.status_code}")
            print(f"Response: {response.text}")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    # Test 3: Detailed status
    print("\n\n3️⃣ Testing /api/trading/detailed_status")
    print("-" * 70)
    try:
        response = requests.get(f"{base_url}/api/trading/detailed_status")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Status: {response.status_code}")
            print(f"📊 Summary:")
            print(f"   Running: {data.get('running', 'N/A')}")
            print(f"   Symbols: {data.get('symbols', 'N/A')}")
            
            if 'account' in data:
                account = data['account']
                if 'balance' in account:
                    balance = account['balance']
                    print(f"   Current Balance: {balance.get('current_balance', 'N/A')}")
                    print(f"   Available Balance: {balance.get('available_balance', 'N/A')}")
            
            if 'slot_allocation' in data:
                print(f"   Slot Allocation: {data['slot_allocation']}")
                
            if 'stats' in data:
                print(f"   Stats: {data['stats']}")
        else:
            print(f"❌ Status: {response.status_code}")
            print(f"Response: {response.text}")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    print("\n" + "="*70)
    print("TEST COMPLETED")
    print("="*70)

if __name__ == "__main__":
    print("\n⚠️  Make sure your trading system is running!")
    print("Starting tests in 2 seconds...\n")
    
    import time
    time.sleep(2)
    
    test_api_endpoints()