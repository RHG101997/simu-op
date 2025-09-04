#!/usr/bin/env python3
"""
Test script for the Simu-Opt Web API.

This script tests the web API endpoints without starting the full server.
"""

import asyncio
import json
from simu_opt.web.app import get_algorithms, validate_optimization, start_optimization

async def test_web_api():
    print("Testing Simu-Opt Web API...")
    print("=" * 50)
    
    # Test 1: Get algorithms
    print("1. Testing /api/algorithms endpoint...")
    try:
        result = await get_algorithms()
        algorithms = [algo["name"] for algo in result["algorithms"]]
        print(f"   [SUCCESS] Found algorithms: {algorithms}")
    except Exception as e:
        print(f"   [FAILED] {e}")
    
    # Test 2: Validate optimization schema
    print("\n2. Testing /api/validate endpoint...")
    try:
        from simu_opt.web.app import OptimizationRequest, SystemRequest, VariableRequest, ObjectiveRequest, AlgorithmRequest
        
        request = OptimizationRequest(
            name="Test Optimization",
            system=SystemRequest(
                name="Test System",
                variables=[VariableRequest(name="x", type="continuous", bounds=(-5.0, 5.0))],
                objectives=[ObjectiveRequest(name="f", type="minimize", expression="x**2")]
            ),
            algorithm=AlgorithmRequest(name="scipy_minimize")
        )
        
        result = await validate_optimization(request)
        if result["valid"]:
            print("   [SUCCESS] Success! Schema validation passed")
        else:
            print(f"   [FAILED] Validation failed: {result['errors']}")
    except Exception as e:
        print(f"   [FAILED] Failed: {e}")
    
    # Test 3: Start optimization
    print("\n3. Testing /api/optimize endpoint...")
    try:
        result = await start_optimization(request)
        opt_id = result["optimization_id"]
        print(f"   [SUCCESS] Success! Started optimization with ID: {opt_id}")
        
        # Wait a moment for it to complete
        await asyncio.sleep(1)
        
        # Check status
        from simu_opt.web.app import get_optimization_status
        status = await get_optimization_status(opt_id)
        print(f"   [SUCCESS] Optimization status: {status['status']}")
        
    except Exception as e:
        print(f"   [FAILED] Failed: {e}")
    
    print("\n[COMPLETED] Web API tests finished!")

if __name__ == "__main__":
    asyncio.run(test_web_api())