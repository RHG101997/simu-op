"""
SciPy-based optimization algorithms.

This module provides implementations of optimization algorithms using SciPy.
"""

from typing import Any, Dict, List, Optional, Callable
import numpy as np
from scipy.optimize import minimize, differential_evolution, minimize_scalar

from .base import OptimizationAlgorithm, OptimizationResult, register_algorithm
from ..schemas.schema import VariableSchema, VariableType


def _variables_to_bounds(variables: List[VariableSchema]) -> List[tuple]:
    """Convert variable schemas to SciPy bounds format."""
    bounds = []
    for var in variables:
        if var.type == VariableType.BINARY:
            bounds.append((0, 1))
        elif var.type in [VariableType.CONTINUOUS, VariableType.INTEGER]:
            if var.bounds:
                bounds.append(var.bounds)
            else:
                bounds.append((None, None))
        elif var.type == VariableType.CATEGORICAL:
            # Map categorical to integer indices
            bounds.append((0, len(var.categories) - 1))
    return bounds


@register_algorithm("scipy_minimize")
class ScipyMinimize(OptimizationAlgorithm):
    """
    SciPy minimize algorithm wrapper.
    
    Supports various local optimization methods including:
    - BFGS, L-BFGS-B, CG, Newton-CG
    - SLSQP (Sequential Least Squares Programming)
    - trust-constr (Trust Region Constrained)
    """
    
    def optimize(
        self,
        objective_func: Callable[[np.ndarray], float],
        variables: List[VariableSchema],
        constraints: Optional[List[Callable[[np.ndarray], float]]] = None,
        **kwargs
    ) -> OptimizationResult:
        
        method = self.config.get("method", "BFGS")
        max_iterations = self.config.get("max_iterations", 1000)
        tolerance = self.config.get("tolerance", 1e-6)
        
        # Convert variables to bounds
        bounds = _variables_to_bounds(variables) if method in ["L-BFGS-B", "SLSQP", "trust-constr"] else None
        
        # Initial guess
        x0 = []
        for var in variables:
            if var.default is not None:
                x0.append(var.default)
            elif var.bounds:
                # Use midpoint of bounds
                x0.append((var.bounds[0] + var.bounds[1]) / 2)
            else:
                x0.append(0.0)
        x0 = np.array(x0)
        
        # Convert constraints to SciPy format
        scipy_constraints = []
        if constraints:
            for i, constraint_func in enumerate(constraints):
                scipy_constraints.append({
                    'type': 'ineq',
                    'fun': lambda x, cf=constraint_func: -cf(x)  # SciPy uses >= 0
                })
        
        # Track convergence
        convergence_history = []
        solution_history = []
        
        def callback(xk):
            convergence_history.append(objective_func(xk))
            solution_history.append(xk.copy())
        
        try:
            result = minimize(
                objective_func,
                x0,
                method=method,
                bounds=bounds,
                constraints=scipy_constraints if scipy_constraints else None,
                callback=callback,
                options={
                    'maxiter': max_iterations,
                    'ftol': tolerance,
                    'gtol': tolerance
                }
            )
            
            return OptimizationResult(
                success=result.success,
                message=result.message,
                x=result.x,
                fun=result.fun,
                nit=result.nit,
                nfev=result.nfev,
                convergence_history=convergence_history,
                solution_history=solution_history,
                metadata={"scipy_result": result}
            )
            
        except Exception as e:
            return OptimizationResult(
                success=False,
                message=f"Optimization failed: {str(e)}",
                x=x0,
                fun=float('inf'),
                nit=0,
                nfev=0
            )
    
    def supports_constraints(self) -> bool:
        method = self.config.get("method", "BFGS")
        return method in ["SLSQP", "trust-constr", "COBYLA"]
    
    def supports_multi_objective(self) -> bool:
        return False


@register_algorithm("differential_evolution")
class DifferentialEvolution(OptimizationAlgorithm):
    """
    Differential Evolution global optimization algorithm.
    
    Good for global optimization problems with bounds.
    """
    
    def optimize(
        self,
        objective_func: Callable[[np.ndarray], float],
        variables: List[VariableSchema],
        constraints: Optional[List[Callable[[np.ndarray], float]]] = None,
        **kwargs
    ) -> OptimizationResult:
        
        bounds = _variables_to_bounds(variables)
        max_iterations = self.config.get("max_iterations", 1000)
        population_size = self.config.get("population_size", 15)
        seed = self.config.get("seed", None)
        
        # Convert constraints
        scipy_constraints = None
        if constraints:
            scipy_constraints = []
            for constraint_func in constraints:
                scipy_constraints.append({
                    'type': 'ineq',
                    'fun': lambda x, cf=constraint_func: -cf(x)
                })
        
        convergence_history = []
        solution_history = []
        
        def callback(xk, convergence):
            convergence_history.append(objective_func(xk))
            solution_history.append(xk.copy())
        
        try:
            result = differential_evolution(
                objective_func,
                bounds,
                maxiter=max_iterations,
                popsize=population_size,
                seed=seed,
                constraints=scipy_constraints,
                callback=callback
            )
            
            return OptimizationResult(
                success=result.success,
                message=result.message,
                x=result.x,
                fun=result.fun,
                nit=result.nit,
                nfev=result.nfev,
                convergence_history=convergence_history,
                solution_history=solution_history,
                metadata={"scipy_result": result}
            )
            
        except Exception as e:
            return OptimizationResult(
                success=False,
                message=f"Optimization failed: {str(e)}",
                x=np.array([b[0] if b[0] is not None else 0.0 for b in bounds]),
                fun=float('inf'),
                nit=0,
                nfev=0
            )
    
    def supports_constraints(self) -> bool:
        return True
    
    def supports_multi_objective(self) -> bool:
        return False


@register_algorithm("scipy_minimize_scalar")
class ScipyMinimizeScalar(OptimizationAlgorithm):
    """
    SciPy scalar minimization for single-variable problems.
    """
    
    def optimize(
        self,
        objective_func: Callable[[np.ndarray], float],
        variables: List[VariableSchema],
        constraints: Optional[List[Callable[[np.ndarray], float]]] = None,
        **kwargs
    ) -> OptimizationResult:
        
        if len(variables) != 1:
            return OptimizationResult(
                success=False,
                message="Scalar minimization only supports single variables",
                x=np.array([0.0]),
                fun=float('inf'),
                nit=0,
                nfev=0
            )
        
        method = self.config.get("method", "brent")
        var = variables[0]
        bounds = var.bounds if var.bounds else (None, None)
        
        # Wrapper for scalar function
        def scalar_func(x):
            return objective_func(np.array([x]))
        
        try:
            result = minimize_scalar(
                scalar_func,
                bounds=bounds,
                method=method
            )
            
            return OptimizationResult(
                success=result.success,
                message=result.message,
                x=np.array([result.x]),
                fun=result.fun,
                nit=result.nit,
                nfev=result.nfev,
                metadata={"scipy_result": result}
            )
            
        except Exception as e:
            return OptimizationResult(
                success=False,
                message=f"Optimization failed: {str(e)}",
                x=np.array([bounds[0] if bounds[0] is not None else 0.0]),
                fun=float('inf'),
                nit=0,
                nfev=0
            )
    
    def supports_constraints(self) -> bool:
        return False
    
    def supports_multi_objective(self) -> bool:
        return False