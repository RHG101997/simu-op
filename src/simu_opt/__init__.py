"""
Simu-Opt: A modular, schema-driven optimization framework.

This package provides tools for solving optimization problems and parameter 
optimization for systems defined through schemas, with both command-line 
and web-based interfaces.
"""

__version__ = "0.1.0"
__author__ = "RHG"

from .core.optimizer import Optimizer
from .core.system import System
from .schemas.schema import OptimizationSchema, VariableSchema, SystemSchema

__all__ = [
    "Optimizer",
    "System", 
    "OptimizationSchema",
    "VariableSchema",
    "SystemSchema",
]