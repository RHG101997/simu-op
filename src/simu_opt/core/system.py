"""
System class for representing optimization systems.

This module provides a high-level System class that wraps SystemSchema
with additional functionality.
"""

from typing import Any, Dict, List, Optional, Callable
import numpy as np

from ..schemas.schema import SystemSchema, VariableSchema, ObjectiveSchema, ConstraintSchema
from ..simulation.engine import SimulationEngine


class System:
    """
    High-level system representation for optimization problems.
    
    This class provides a convenient interface for working with optimization
    systems, wrapping the underlying schema with additional functionality.
    """
    
    def __init__(self, schema: SystemSchema):
        self.schema = schema
        self.simulation_engine = SimulationEngine()
    
    @property
    def name(self) -> str:
        """Get system name."""
        return self.schema.name
    
    @property
    def description(self) -> str:
        """Get system description."""
        return self.schema.description or ""
    
    @property
    def variables(self) -> List[VariableSchema]:
        """Get system variables."""
        return self.schema.variables
    
    @property
    def objectives(self) -> List[ObjectiveSchema]:
        """Get system objectives."""
        return self.schema.objectives
    
    @property
    def constraints(self) -> List[ConstraintSchema]:
        """Get system constraints."""
        return self.schema.constraints or []
    
    @property
    def dimension(self) -> int:
        """Get number of variables (problem dimension)."""
        return len(self.schema.variables)
    
    def get_bounds(self) -> List[tuple]:
        """Get variable bounds in format suitable for optimizers."""
        bounds = []
        for var in self.schema.variables:
            if var.type.value == "binary":
                bounds.append((0, 1))
            elif var.type.value in ["continuous", "integer"]:
                if var.bounds:
                    bounds.append(var.bounds)
                else:
                    bounds.append((None, None))
            elif var.type.value == "categorical":
                bounds.append((0, len(var.categories) - 1))
        return bounds
    
    def get_initial_guess(self) -> np.ndarray:
        """Get initial guess for optimization variables."""
        x0 = []
        for var in self.schema.variables:
            if var.default is not None:
                x0.append(var.default)
            elif var.bounds:
                # Use midpoint of bounds
                x0.append((var.bounds[0] + var.bounds[1]) / 2)
            elif var.type.value == "categorical":
                # Use first category
                x0.append(0)
            else:
                x0.append(0.0)
        return np.array(x0)
    
    def create_objective_function(self, objective_index: int = 0) -> Callable[[np.ndarray], float]:
        """Create objective function for a specific objective."""
        return self.simulation_engine.create_objective_function(self.schema, objective_index)
    
    def create_constraint_functions(self) -> List[Callable[[np.ndarray], float]]:
        """Create constraint functions."""
        return self.simulation_engine.create_constraint_functions(self.schema)
    
    def evaluate_objectives(self, x: np.ndarray) -> List[float]:
        """Evaluate all objectives at point x."""
        results = []
        for i in range(len(self.schema.objectives)):
            obj_func = self.create_objective_function(i)
            results.append(obj_func(x))
        return results
    
    def evaluate_constraints(self, x: np.ndarray) -> List[float]:
        """Evaluate all constraints at point x."""
        constraint_funcs = self.create_constraint_functions()
        return [func(x) for func in constraint_funcs]
    
    def is_feasible(self, x: np.ndarray, tolerance: float = 1e-6) -> bool:
        """Check if point x is feasible (satisfies all constraints)."""
        if not self.schema.constraints:
            return True
        
        constraint_values = self.evaluate_constraints(x)
        return all(val >= -tolerance for val in constraint_values)
    
    def get_variable_names(self) -> List[str]:
        """Get list of variable names."""
        return [var.name for var in self.schema.variables]
    
    def get_objective_names(self) -> List[str]:
        """Get list of objective names."""
        return [obj.name for obj in self.schema.objectives]
    
    def get_constraint_names(self) -> List[str]:
        """Get list of constraint names."""
        return [constr.name for constr in (self.schema.constraints or [])]
    
    def decode_solution(self, x: np.ndarray) -> Dict[str, Any]:
        """
        Decode optimization solution to meaningful variable values.
        
        Args:
            x: Solution array from optimizer
            
        Returns:
            Dictionary mapping variable names to decoded values
        """
        solution = {}
        
        for i, var in enumerate(self.schema.variables):
            if i < len(x):
                value = x[i]
                
                if var.type.value == "integer":
                    value = int(round(value))
                elif var.type.value == "binary":
                    value = bool(round(value))
                elif var.type.value == "categorical":
                    cat_index = int(round(value))
                    if var.categories and 0 <= cat_index < len(var.categories):
                        value = var.categories[cat_index]
                    else:
                        value = f"category_{cat_index}"
                
                solution[var.name] = value
        
        return solution
    
    def summary(self) -> str:
        """Get a summary string of the system."""
        lines = [
            f"System: {self.name}",
            f"Description: {self.description}",
            f"Variables: {len(self.variables)}",
            f"Objectives: {len(self.objectives)}",
            f"Constraints: {len(self.constraints)}",
        ]
        
        if self.variables:
            lines.append("\nVariables:")
            for var in self.variables:
                bounds_str = f" [{var.bounds[0]}, {var.bounds[1]}]" if var.bounds else ""
                cats_str = f" {var.categories}" if var.categories else ""
                lines.append(f"  - {var.name} ({var.type.value}){bounds_str}{cats_str}")
        
        if self.objectives:
            lines.append("\nObjectives:")
            for obj in self.objectives:
                lines.append(f"  - {obj.name} ({obj.type.value}): {obj.expression}")
        
        if self.constraints:
            lines.append("\nConstraints:")
            for constr in self.constraints:
                lines.append(f"  - {constr.name} ({constr.type.value}): {constr.expression}")
        
        return "\n".join(lines)