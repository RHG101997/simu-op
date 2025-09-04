#!/usr/bin/env python3
"""
Simple script to start the Simu-Opt web interface.

Run this script to start the web server on localhost:8000
"""

import uvicorn

if __name__ == "__main__":
    print("Starting Simu-Opt Web Interface...")
    print("Open your browser to: http://localhost:8000")
    print("Press Ctrl+C to stop the server")
    print("-" * 50)
    
    uvicorn.run(
        "simu_opt.web.app:app",
        host="127.0.0.1",
        port=8000,
        reload=False,
        log_level="info"
    )