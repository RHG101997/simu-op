"""
Simulation execution engine.

This module provides the core simulation engine that can execute both
schema-driven simulations and custom Python code.
"""

import ast
import sys
import traceback
from typing import Any, Dict, List, Optional, Callable
import numpy as np
from pathlib import Path

from ..schemas.schema import SystemSchema, VariableSchema, ObjectiveSchema, ConstraintSchema


class SimulationError(Exception):
    """Exception raised when simulation execution fails."""
    pass


class ExpressionEvaluator:
    """Evaluates mathematical expressions safely."""
    
    # Safe functions and constants that can be used in expressions
    SAFE_FUNCTIONS = {
        'abs': abs,
        'min': min,
        'max': max,
        'sum': sum,
        'len': len,
        'round': round,
        'pow': pow,
        'sqrt': np.sqrt,
        'sin': np.sin,
        'cos': np.cos,
        'tan': np.tan,
        'exp': np.exp,
        'log': np.log,
        'log10': np.log10,
        'pi': np.pi,
        'e': np.e,
        'inf': np.inf,
    }
    
    def __init__(self):
        self.namespace = self.SAFE_FUNCTIONS.copy()
    
    def evaluate(self, expression: str, variables: Dict[str, Any]) -> Any:
        """
        Safely evaluate a mathematical expression.
        
        Args:
            expression: The expression to evaluate
            variables: Dictionary of variable names and values
            
        Returns:
            The result of the expression evaluation
            
        Raises:
            SimulationError: If the expression cannot be evaluated safely
        """
        try:
            # Create namespace with variables and safe functions
            eval_namespace = self.namespace.copy()
            eval_namespace.update(variables)
            
            # Parse the expression to check for unsafe constructs
            tree = ast.parse(expression, mode='eval')
            self._check_ast_safety(tree)
            
            # Evaluate the expression
            result = eval(compile(tree, '<expression>', 'eval'), eval_namespace)
            return result
            
        except Exception as e:
            raise SimulationError(f"Error evaluating expression '{expression}': {str(e)}")
    
    def _check_ast_safety(self, node):
        """Check if an AST node contains only safe constructs."""
        # List of definitely unsafe constructs to block
        unsafe_types = [
            ast.Import, ast.ImportFrom, ast.Global, ast.Nonlocal,
            ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef, 
            ast.Delete, ast.For, ast.While, ast.If, ast.With, ast.AsyncWith,
            ast.Raise, ast.Try, ast.Assert, ast.Return, ast.Yield, ast.YieldFrom,
            ast.Lambda  # Lambda functions could be dangerous
        ]
        
        # Add Exec for older Python versions (removed in Python 3)
        if hasattr(ast, 'Exec'):
            unsafe_types.append(ast.Exec)
            
        unsafe_types = tuple(unsafe_types)
        
        for child in ast.walk(node):
            if isinstance(child, unsafe_types):
                raise SimulationError(f"Unsafe construct in expression: {type(child).__name__}")
            
            # Check for unsafe function calls
            if isinstance(child, ast.Call):
                if isinstance(child.func, ast.Name):
                    if child.func.id not in self.SAFE_FUNCTIONS:
                        raise SimulationError(f"Unsafe function call: {child.func.id}")


class SimulationEngine:
    """Core simulation engine for executing optimization problems."""
    
    def __init__(self):
        self.evaluator = ExpressionEvaluator()
        self.custom_globals = {}
    
    def load_simulation_file(self, filepath: str):
        """Load and execute a Python simulation file."""
        try:
            path = Path(filepath)
            if not path.exists():
                raise SimulationError(f"Simulation file not found: {filepath}")
            
            with open(path, 'r') as f:
                code = f.read()
            
            # Execute the file in a controlled namespace
            exec(code, self.custom_globals)
            
        except Exception as e:
            raise SimulationError(f"Error loading simulation file {filepath}: {str(e)}")
    
    def create_objective_function(
        self,
        system: SystemSchema,
        objective_index: int = 0
    ) -> Callable[[np.ndarray], float]:
        """
        Create an objective function from the system schema.
        
        Args:
            system: The system schema
            objective_index: Index of the objective to use (for multi-objective)
            
        Returns:
            A callable objective function that takes a numpy array and returns a float
        """
        if objective_index >= len(system.objectives):
            raise SimulationError(f"Objective index {objective_index} out of range")
        
        objective = system.objectives[objective_index]
        
        def objective_function(x: np.ndarray) -> float:
            try:
                # Create variable mapping
                variables = {}
                for i, var_schema in enumerate(system.variables):
                    if i < len(x):
                        variables[var_schema.name] = float(x[i])
                
                # Add system parameters
                if system.parameters:
                    variables.update(system.parameters)
                
                # Handle schema-driven evaluation
                if objective.expression:
                    result = self.evaluator.evaluate(objective.expression, variables)
                    
                    # Handle minimize/maximize
                    if objective.type.value == "maximize":
                        result = -result
                    
                    return float(result)
                
                # Handle custom Python simulation
                elif system.simulation_code:
                    return self._execute_custom_simulation(system.simulation_code, variables, objective)
                
                # Handle simulation file
                elif system.simulation_file:
                    if not self.custom_globals:
                        self.load_simulation_file(system.simulation_file)
                    return self._execute_file_simulation(variables, objective)
                
                else:
                    raise SimulationError("No simulation method specified")
                
            except Exception as e:
                # Return a penalty value for failed evaluations, but not inf which causes issues
                print(f"Warning: Objective evaluation failed: {e}")
                return 1e10
        
        return objective_function
    
    def create_constraint_functions(
        self,
        system: SystemSchema
    ) -> List[Callable[[np.ndarray], float]]:
        """
        Create constraint functions from the system schema.
        
        Returns:
            List of constraint functions (should return >= 0 for feasible points)
        """
        if not system.constraints:
            return []
        
        constraint_functions = []
        
        for constraint in system.constraints:
            def constraint_function(x: np.ndarray, constr=constraint) -> float:
                try:
                    # Create variable mapping
                    variables = {}
                    for i, var_schema in enumerate(system.variables):
                        if i < len(x):
                            variables[var_schema.name] = float(x[i])
                    
                    # Add system parameters
                    if system.parameters:
                        variables.update(system.parameters)
                    
                    result = self.evaluator.evaluate(constr.expression, variables)
                    
                    # Convert constraint types to >= 0 format
                    if constr.type.value == "equality":
                        # For equality constraints, return -|result|
                        return -abs(float(result))
                    elif constr.type.value == "inequality":
                        # Assuming expression should be >= 0
                        return float(result)
                    else:  # bound constraint
                        # Handle bound constraints based on bounds
                        if constr.bounds:
                            lower, upper = constr.bounds
                            val = float(result)
                            # Both bounds must be satisfied
                            return min(val - lower, upper - val)
                        else:
                            return float(result)
                
                except Exception as e:
                    # Return negative value for failed constraint evaluation
                    print(f"Warning: Constraint evaluation failed: {e}")
                    return -1e10
            
            constraint_functions.append(constraint_function)
        
        return constraint_functions
    
    def _execute_custom_simulation(
        self,
        simulation_code: str,
        variables: Dict[str, Any],
        objective: ObjectiveSchema
    ) -> float:
        """Execute custom Python simulation code."""
        try:
            # Create a namespace with variables
            namespace = variables.copy()
            namespace.update(self.evaluator.SAFE_FUNCTIONS)
            
            # Execute the simulation code
            exec(simulation_code, namespace)
            
            # Look for the objective function or value
            if objective.name in namespace:
                result = namespace[objective.name]
            elif 'result' in namespace:
                result = namespace['result']
            elif 'objective' in namespace:
                result = namespace['objective']
            else:
                # Try to evaluate the objective expression in the new namespace
                result = self.evaluator.evaluate(objective.expression, namespace)
            
            # Handle minimize/maximize
            if objective.type.value == "maximize":
                result = -result
            
            return float(result)
            
        except Exception as e:
            raise SimulationError(f"Error in custom simulation: {str(e)}")
    
    def _execute_file_simulation(
        self,
        variables: Dict[str, Any],
        objective: ObjectiveSchema
    ) -> float:
        """Execute simulation using loaded file globals."""
        try:
            # Update globals with current variables
            globals_copy = self.custom_globals.copy()
            globals_copy.update(variables)
            
            # Look for objective function in loaded globals
            if objective.name in globals_copy and callable(globals_copy[objective.name]):
                result = globals_copy[objective.name](**variables)
            elif 'simulate' in globals_copy and callable(globals_copy['simulate']):
                result = globals_copy['simulate'](**variables)
            else:
                # Try to evaluate the expression
                result = self.evaluator.evaluate(objective.expression, globals_copy)
            
            # Handle minimize/maximize
            if objective.type.value == "maximize":
                result = -result
            
            return float(result)
            
        except Exception as e:
            raise SimulationError(f"Error in file simulation: {str(e)}")