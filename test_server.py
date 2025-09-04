#!/usr/bin/env python3
"""
Test if the web server is running by making HTTP requests.
"""

import requests
import json
import time

def test_server():
    base_url = "http://localhost:8000"
    
    try:
        print("Testing Simu-Opt Web Server...")
        
        # Test 1: Home page
        print("1. Testing home page...")
        response = requests.get(f"{base_url}/")
        if response.status_code == 200:
            print("   [SUCCESS] Home page accessible")
        else:
            print(f"   [FAILED] Home page returned {response.status_code}")
        
        # Test 2: Algorithms API
        print("2. Testing algorithms API...")
        response = requests.get(f"{base_url}/api/algorithms")
        if response.status_code == 200:
            data = response.json()
            algorithms = [algo["name"] for algo in data["algorithms"]]
            print(f"   [SUCCESS] Found algorithms: {algorithms}")
        else:
            print(f"   [FAILED] Algorithms API returned {response.status_code}")
        
        # Test 3: API docs
        print("3. Testing API documentation...")
        response = requests.get(f"{base_url}/docs")
        if response.status_code == 200:
            print("   [SUCCESS] API docs accessible")
        else:
            print(f"   [FAILED] API docs returned {response.status_code}")
        
        # Test 4: Submit simple optimization
        print("4. Testing optimization submission...")
        optimization_data = {
            "name": "Test Optimization",
            "system": {
                "name": "Test System",
                "variables": [{"name": "x", "type": "continuous", "bounds": [-5.0, 5.0]}],
                "objectives": [{"name": "f", "type": "minimize", "expression": "x**2"}]
            },
            "algorithm": {"name": "scipy_minimize", "parameters": {"method": "BFGS"}}
        }
        
        response = requests.post(f"{base_url}/api/optimize", 
                               json=optimization_data,
                               headers={"Content-Type": "application/json"})
        
        if response.status_code == 200:
            data = response.json()
            opt_id = data["optimization_id"]
            print(f"   [SUCCESS] Started optimization: {opt_id}")
            
            # Wait and check status
            time.sleep(2)
            status_response = requests.get(f"{base_url}/api/optimize/{opt_id}/status")
            if status_response.status_code == 200:
                status_data = status_response.json()
                print(f"   [SUCCESS] Optimization status: {status_data['status']}")
            else:
                print(f"   [FAILED] Status check returned {status_response.status_code}")
        else:
            print(f"   [FAILED] Optimization submission returned {response.status_code}")
    
    except requests.exceptions.ConnectionError:
        print("[ERROR] Cannot connect to server. Make sure it's running on localhost:8000")
        print("Start the server with: python start_web_simple.py")
    except Exception as e:
        print(f"[ERROR] Test failed: {e}")

if __name__ == "__main__":
    test_server()