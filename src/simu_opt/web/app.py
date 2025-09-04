"""
Web-based GUI application for simu-opt.

This module provides a FastAPI-based web interface for creating and running
optimization problems through a browser interface.
"""

import json
import asyncio
from typing import Any, Dict, List, Optional
from pathlib import Path

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import uvicorn

from ..core.optimizer import Optimizer, OptimizerError
from ..schemas.schema import OptimizationSchema, SystemSchema, VariableSchema, ObjectiveSchema, ConstraintSchema, AlgorithmConfig
from ..algorithms.base import AlgorithmRegistry, OptimizationResult


# Pydantic models for API
class VariableRequest(BaseModel):
    name: str
    type: str
    bounds: Optional[tuple[float, float]] = None
    categories: Optional[List[str]] = None
    default: Optional[Any] = None
    description: Optional[str] = None


class ObjectiveRequest(BaseModel):
    name: str
    type: str
    expression: str
    weight: float = 1.0
    description: Optional[str] = None


class ConstraintRequest(BaseModel):
    name: str
    type: str
    expression: str
    bounds: Optional[tuple[float, float]] = None
    description: Optional[str] = None


class SystemRequest(BaseModel):
    name: str
    description: Optional[str] = None
    variables: List[VariableRequest]
    objectives: List[ObjectiveRequest]
    constraints: Optional[List[ConstraintRequest]] = []
    simulation_code: Optional[str] = None
    simulation_file: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = {}


class AlgorithmRequest(BaseModel):
    name: str
    parameters: Dict[str, Any] = {}
    max_iterations: int = 100
    tolerance: float = 1e-6
    seed: Optional[int] = None


class OptimizationRequest(BaseModel):
    name: str
    description: Optional[str] = None
    system: SystemRequest
    algorithm: AlgorithmRequest


class OptimizationStatus(BaseModel):
    status: str  # "running", "completed", "failed"
    progress: Optional[float] = None
    message: Optional[str] = None
    current_iteration: Optional[int] = None
    best_value: Optional[float] = None


# Create FastAPI app
app = FastAPI(
    title="Simu-Opt Web Interface",
    description="Web-based interface for the Simu-Opt optimization framework",
    version="0.1.0"
)

# Templates and static files
templates_dir = Path(__file__).parent / "templates"
static_dir = Path(__file__).parent / "static"

if templates_dir.exists():
    templates = Jinja2Templates(directory=str(templates_dir))

if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# Load algorithms on startup
from ..algorithms import scipy_algorithms

# Global state for running optimizations
running_optimizations: Dict[str, Any] = {}


@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the main application page."""
    if templates_dir.exists() and 'templates' in globals():
        return templates.TemplateResponse("index.html", {"request": {}})
    else:
        return HTMLResponse("""
        <!DOCTYPE html>
        <html>
            <head>
                <title>Simu-Opt Web Interface</title>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
            </head>
            <body class="bg-light">
                <div class="container mt-5">
                    <div class="row justify-content-center">
                        <div class="col-md-8">
                            <div class="card">
                                <div class="card-header bg-primary text-white">
                                    <h1 class="card-title mb-0">🎯 Simu-Opt Web Interface</h1>
                                </div>
                                <div class="card-body">
                                    <p class="lead">Welcome to the Simu-Opt optimization framework!</p>
                                    <div class="alert alert-info">
                                        <strong>📖 API Documentation:</strong> 
                                        <a href="/docs" class="btn btn-outline-primary btn-sm ms-2">View API Docs</a>
                                    </div>
                                    <div class="alert alert-success">
                                        <strong>✅ Server Status:</strong> Running successfully on localhost:8000
                                    </div>
                                    <h5>Available Endpoints:</h5>
                                    <ul>
                                        <li><code>GET /api/algorithms</code> - List available algorithms</li>
                                        <li><code>POST /api/validate</code> - Validate optimization schema</li>
                                        <li><code>POST /api/optimize</code> - Start optimization</li>
                                        <li><code>GET /api/optimize/{id}/status</code> - Check status</li>
                                        <li><code>POST /api/examples</code> - Generate examples</li>
                                    </ul>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
            </body>
        </html>
        """)


@app.get("/api/algorithms")
async def get_algorithms():
    """Get list of available optimization algorithms."""
    try:
        algorithms = []
        for name in AlgorithmRegistry.list_algorithms():
            info = AlgorithmRegistry.get_algorithm_info(name)
            algorithms.append({
                "name": name,
                "description": info.get("description", ""),
                "supports_constraints": info.get("supports_constraints", False),
                "supports_multi_objective": info.get("supports_multi_objective", False)
            })
        return {"algorithms": algorithms}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/validate")
async def validate_optimization(request: OptimizationRequest):
    """Validate an optimization request."""
    try:
        # Convert request to schema
        schema_dict = request.dict()
        schema = OptimizationSchema(**schema_dict)
        
        # Validate
        optimizer = Optimizer()
        errors = optimizer.validate_schema(schema)
        
        return {
            "valid": len(errors) == 0,
            "errors": errors
        }
    except Exception as e:
        return {
            "valid": False,
            "errors": [str(e)]
        }


@app.post("/api/optimize")
async def start_optimization(request: OptimizationRequest):
    """Start an optimization run."""
    try:
        # Generate unique ID for this optimization
        import uuid
        opt_id = str(uuid.uuid4())
        
        # Convert request to schema
        schema_dict = request.dict()
        schema = OptimizationSchema(**schema_dict)
        
        # Create optimizer
        optimizer = Optimizer.from_schema_dict(schema_dict)
        
        # Start optimization in background
        running_optimizations[opt_id] = {
            "status": "running",
            "optimizer": optimizer,
            "result": None,
            "start_time": asyncio.get_event_loop().time()
        }
        
        # Run optimization asynchronously
        asyncio.create_task(run_optimization(opt_id))
        
        return {"optimization_id": opt_id, "status": "started"}
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


async def run_optimization(opt_id: str):
    """Run optimization in background."""
    try:
        opt_data = running_optimizations[opt_id]
        optimizer = opt_data["optimizer"]
        
        # Run optimization (this is blocking, but in asyncio task)
        result = optimizer.optimize()
        
        # Update status
        opt_data["status"] = "completed" if result.success else "failed"
        opt_data["result"] = result
        
    except Exception as e:
        running_optimizations[opt_id]["status"] = "failed"
        running_optimizations[opt_id]["error"] = str(e)


@app.get("/api/optimize/{opt_id}/status")
async def get_optimization_status(opt_id: str):
    """Get status of a running optimization."""
    if opt_id not in running_optimizations:
        raise HTTPException(status_code=404, detail="Optimization not found")
    
    opt_data = running_optimizations[opt_id]
    status = opt_data["status"]
    
    response = {"status": status}
    
    if status == "completed" and opt_data.get("result"):
        result = opt_data["result"]
        response.update({
            "success": result.success,
            "objective_value": result.fun,
            "solution": result.x.tolist(),
            "iterations": result.nit,
            "function_evaluations": result.nfev,
            "message": result.message
        })
    elif status == "failed":
        response["error"] = opt_data.get("error", "Unknown error")
    
    return response


@app.get("/api/optimize/{opt_id}/result")
async def get_optimization_result(opt_id: str):
    """Get detailed results of a completed optimization."""
    if opt_id not in running_optimizations:
        raise HTTPException(status_code=404, detail="Optimization not found")
    
    opt_data = running_optimizations[opt_id]
    
    if opt_data["status"] != "completed":
        raise HTTPException(status_code=400, detail="Optimization not completed")
    
    result = opt_data["result"]
    if not result:
        raise HTTPException(status_code=500, detail="No result available")
    
    return {
        "success": result.success,
        "message": result.message,
        "objective_value": result.fun,
        "solution": result.x.tolist(),
        "iterations": result.nit,
        "function_evaluations": result.nfev,
        "convergence_history": result.convergence_history,
        "solution_history": [x.tolist() for x in result.solution_history] if result.solution_history else None
    }


@app.websocket("/ws/optimize/{opt_id}")
async def optimization_websocket(websocket: WebSocket, opt_id: str):
    """WebSocket endpoint for real-time optimization updates."""
    await websocket.accept()
    
    try:
        while True:
            if opt_id not in running_optimizations:
                await websocket.send_json({"error": "Optimization not found"})
                break
            
            opt_data = running_optimizations[opt_id]
            status = opt_data["status"]
            
            if status in ["completed", "failed"]:
                if status == "completed" and opt_data.get("result"):
                    result = opt_data["result"]
                    await websocket.send_json({
                        "status": "completed",
                        "success": result.success,
                        "objective_value": result.fun,
                        "iterations": result.nit
                    })
                else:
                    await websocket.send_json({
                        "status": "failed",
                        "error": opt_data.get("error", "Unknown error")
                    })
                break
            else:
                await websocket.send_json({"status": "running"})
            
            await asyncio.sleep(1)  # Update every second
            
    except WebSocketDisconnect:
        pass


@app.post("/api/examples")
async def create_example_schema(problem_type: str = "simple"):
    """Create an example optimization schema."""
    examples = {
        "simple": {
            "name": "Simple Quadratic Optimization",
            "description": "Minimize a simple quadratic function",
            "system": {
                "name": "Quadratic System",
                "variables": [{"name": "x", "type": "continuous", "bounds": [-10.0, 10.0]}],
                "objectives": [{"name": "minimize_quadratic", "type": "minimize", "expression": "(x - 2)**2 + 1"}]
            },
            "algorithm": {"name": "scipy_minimize", "parameters": {"method": "BFGS"}}
        }
    }
    
    if problem_type not in examples:
        raise HTTPException(status_code=400, detail=f"Unknown problem type: {problem_type}")
    
    return examples[problem_type]


def create_web_app() -> FastAPI:
    """Factory function to create the web application."""
    return app


def run_server(host: str = "127.0.0.1", port: int = 8000, reload: bool = False):
    """Run the web server."""
    uvicorn.run("simu_opt.web.app:app", host=host, port=port, reload=reload)