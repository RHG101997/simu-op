"""
Base classes for optimization algorithms.

This module provides abstract base classes and interfaces for implementing
optimization algorithms in a modular way.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple, Callable
import numpy as np
from dataclasses import dataclass

from ..schemas.schema import OptimizationSchema, VariableSchema


@dataclass
class OptimizationResult:
    """Result of an optimization run."""
    
    success: bool
    message: str
    x: np.ndarray  # Best solution found
    fun: float     # Best objective value
    nit: int       # Number of iterations
    nfev: int      # Number of function evaluations
    convergence_history: Optional[List[float]] = None
    solution_history: Optional[List[np.ndarray]] = None
    metadata: Optional[Dict[str, Any]] = None


class OptimizationAlgorithm(ABC):
    """Abstract base class for optimization algorithms."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.name = self.__class__.__name__
        
    @abstractmethod
    def optimize(
        self,
        objective_func: Callable[[np.ndarray], float],
        variables: List[VariableSchema],
        constraints: Optional[List[Callable[[np.ndarray], float]]] = None,
        **kwargs
    ) -> OptimizationResult:
        """
        Run the optimization algorithm.
        
        Args:
            objective_func: Function to optimize
            variables: Variable definitions
            constraints: Optional constraint functions
            **kwargs: Additional algorithm-specific parameters
            
        Returns:
            OptimizationResult containing the optimization results
        """
        pass
    
    @abstractmethod
    def supports_constraints(self) -> bool:
        """Return whether this algorithm supports constraints."""
        pass
    
    @abstractmethod
    def supports_multi_objective(self) -> bool:
        """Return whether this algorithm supports multi-objective optimization."""
        pass
    
    def get_parameter_info(self) -> Dict[str, Any]:
        """Return information about algorithm parameters."""
        return {
            "name": self.name,
            "description": self.__doc__ or "No description available",
            "parameters": self.config,
            "supports_constraints": self.supports_constraints(),
            "supports_multi_objective": self.supports_multi_objective(),
        }


class AlgorithmRegistry:
    """Registry for optimization algorithms."""
    
    _algorithms: Dict[str, type] = {}
    
    @classmethod
    def register(cls, name: str, algorithm_class: type):
        """Register an algorithm class."""
        if not issubclass(algorithm_class, OptimizationAlgorithm):
            raise ValueError("Algorithm class must inherit from OptimizationAlgorithm")
        cls._algorithms[name] = algorithm_class
    
    @classmethod
    def get_algorithm(cls, name: str, config: Dict[str, Any]) -> OptimizationAlgorithm:
        """Get an algorithm instance by name."""
        if name not in cls._algorithms:
            available = list(cls._algorithms.keys())
            raise ValueError(f"Algorithm '{name}' not found. Available: {available}")
        
        algorithm_class = cls._algorithms[name]
        return algorithm_class(config)
    
    @classmethod
    def list_algorithms(cls) -> List[str]:
        """List all registered algorithms."""
        return list(cls._algorithms.keys())
    
    @classmethod
    def get_algorithm_info(cls, name: str) -> Dict[str, Any]:
        """Get information about an algorithm."""
        if name not in cls._algorithms:
            available = list(cls._algorithms.keys())
            raise ValueError(f"Algorithm '{name}' not found. Available: {available}")
        
        # Create a temporary instance to get info
        algorithm_class = cls._algorithms[name]
        temp_instance = algorithm_class({})
        return temp_instance.get_parameter_info()


def register_algorithm(name: str):
    """Decorator to register an algorithm."""
    def decorator(algorithm_class):
        AlgorithmRegistry.register(name, algorithm_class)
        return algorithm_class
    return decorator