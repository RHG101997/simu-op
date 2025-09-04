#!/usr/bin/env python3
"""
Simple direct startup for the Simu-Opt web interface.
"""

print("Starting Simu-Opt Web Interface...")
print("Open your browser to: http://localhost:8000")
print("Press Ctrl+C to stop the server")
print("-" * 50)

from simu_opt.web.app import app
import uvicorn

# Start server with direct app object
uvicorn.run(app, host="127.0.0.1", port=8000)