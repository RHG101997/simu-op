"""
Core optimizer that orchestrates the optimization process.

This module provides the main Optimizer class that coordinates the schema,
simulation engine, and optimization algorithms.
"""

from typing import Any, Dict, List, Optional
import json
import yaml
from pathlib import Path

from ..schemas.schema import OptimizationSchema, SystemSchema, AlgorithmConfig
from ..simulation.engine import SimulationEngine, SimulationError
from ..algorithms.base import AlgorithmRegistry, OptimizationResult


class OptimizerError(Exception):
    """Exception raised by the Optimizer."""
    pass


class Optimizer:
    """
    Main optimizer class that coordinates the optimization process.
    
    This class provides a high-level interface for running optimization
    problems defined through schemas.
    """
    
    def __init__(self):
        self.simulation_engine = SimulationEngine()
        self._load_algorithms()
    
    def _load_algorithms(self):
        """Load built-in algorithms."""
        # Import algorithm modules to register them
        from ..algorithms import scipy_algorithms
    
    @classmethod
    def from_schema_file(cls, filepath: str) -> 'Optimizer':
        """
        Create an optimizer from a schema file.
        
        Args:
            filepath: Path to JSON or YAML schema file
            
        Returns:
            Optimizer instance loaded with the schema
        """
        optimizer = cls()
        optimizer.load_schema_file(filepath)
        return optimizer
    
    @classmethod
    def from_schema_dict(cls, schema_dict: Dict[str, Any]) -> 'Optimizer':
        """
        Create an optimizer from a schema dictionary.
        
        Args:
            schema_dict: Dictionary containing optimization schema
            
        Returns:
            Optimizer instance loaded with the schema
        """
        optimizer = cls()
        optimizer.load_schema_dict(schema_dict)
        return optimizer
    
    def load_schema_file(self, filepath: str):
        """Load optimization schema from a file."""
        path = Path(filepath)
        if not path.exists():
            raise OptimizerError(f"Schema file not found: {filepath}")
        
        try:
            with open(path, 'r') as f:
                if path.suffix.lower() in ['.yaml', '.yml']:
                    schema_dict = yaml.safe_load(f)
                else:  # Assume JSON
                    schema_dict = json.load(f)
            
            self.load_schema_dict(schema_dict)
            
        except Exception as e:
            raise OptimizerError(f"Error loading schema file {filepath}: {str(e)}")
    
    def load_schema_dict(self, schema_dict: Dict[str, Any]):
        """Load optimization schema from a dictionary."""
        try:
            self.schema = OptimizationSchema(**schema_dict)
        except Exception as e:
            raise OptimizerError(f"Invalid schema: {str(e)}")
    
    def optimize(self, schema: Optional[OptimizationSchema] = None) -> OptimizationResult:
        """
        Run the optimization.
        
        Args:
            schema: Optional schema to use (uses loaded schema if not provided)
            
        Returns:
            OptimizationResult containing the optimization results
        """
        if schema:
            self.schema = schema
        
        if not hasattr(self, 'schema'):
            raise OptimizerError("No schema loaded. Use load_schema_file() or provide schema parameter.")
        
        try:
            # Create objective function
            objective_func = self.simulation_engine.create_objective_function(
                self.schema.system,
                objective_index=0  # TODO: Support multi-objective
            )
            
            # Create constraint functions
            constraint_funcs = self.simulation_engine.create_constraint_functions(
                self.schema.system
            ) if self.schema.system.constraints else None
            
            # Get optimization algorithm
            algorithm = AlgorithmRegistry.get_algorithm(
                self.schema.algorithm.name,
                self.schema.algorithm.parameters
            )
            
            # Verify algorithm capabilities
            if constraint_funcs and not algorithm.supports_constraints():
                raise OptimizerError(
                    f"Algorithm '{self.schema.algorithm.name}' does not support constraints"
                )
            
            if len(self.schema.system.objectives) > 1 and not algorithm.supports_multi_objective():
                raise OptimizerError(
                    f"Algorithm '{self.schema.algorithm.name}' does not support multi-objective optimization"
                )
            
            # Run optimization
            result = algorithm.optimize(
                objective_func,
                self.schema.system.variables,
                constraint_funcs,
                max_iterations=self.schema.algorithm.max_iterations,
                tolerance=self.schema.algorithm.tolerance,
                seed=self.schema.algorithm.seed
            )
            
            return result
            
        except SimulationError as e:
            raise OptimizerError(f"Simulation error: {str(e)}")
        except Exception as e:
            raise OptimizerError(f"Optimization failed: {str(e)}")
    
    def validate_schema(self, schema: OptimizationSchema) -> List[str]:
        """
        Validate an optimization schema.
        
        Args:
            schema: The schema to validate
            
        Returns:
            List of validation errors (empty if valid)
        """
        errors = []
        
        try:
            # Check if algorithm exists
            available_algorithms = AlgorithmRegistry.list_algorithms()
            if schema.algorithm.name not in available_algorithms:
                errors.append(f"Unknown algorithm: {schema.algorithm.name}. "
                            f"Available: {available_algorithms}")
            else:
                # Check algorithm capabilities
                algorithm = AlgorithmRegistry.get_algorithm(
                    schema.algorithm.name, 
                    schema.algorithm.parameters
                )
                
                if schema.system.constraints and not algorithm.supports_constraints():
                    errors.append(f"Algorithm '{schema.algorithm.name}' does not support constraints")
                
                if len(schema.system.objectives) > 1 and not algorithm.supports_multi_objective():
                    errors.append(f"Algorithm '{schema.algorithm.name}' does not support multi-objective optimization")
            
            # Validate simulation setup
            system = schema.system
            if not system.objectives:
                errors.append("System must have at least one objective")
            
            if not system.variables:
                errors.append("System must have at least one variable")
            
            # Check that simulation method is specified
            has_expression = any(obj.expression for obj in system.objectives)
            has_simulation = system.simulation_code or system.simulation_file
            
            if not (has_expression or has_simulation):
                errors.append("System must specify objective expressions, simulation code, or simulation file")
            
            # Validate variable bounds
            for var in system.variables:
                if var.type.value in ["continuous", "integer"] and not var.bounds:
                    errors.append(f"Variable '{var.name}' of type '{var.type.value}' requires bounds")
                if var.type.value == "categorical" and not var.categories:
                    errors.append(f"Variable '{var.name}' of type 'categorical' requires categories")
        
        except Exception as e:
            errors.append(f"Schema validation error: {str(e)}")
        
        return errors
    
    def get_available_algorithms(self) -> List[str]:
        """Get list of available optimization algorithms."""
        return AlgorithmRegistry.list_algorithms()
    
    def get_algorithm_info(self, algorithm_name: str) -> Dict[str, Any]:
        """Get information about a specific algorithm."""
        return AlgorithmRegistry.get_algorithm_info(algorithm_name)