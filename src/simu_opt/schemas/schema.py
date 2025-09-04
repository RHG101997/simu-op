"""
Schema definitions for optimization problems, variables, and systems.

This module provides Pydantic models for defining optimization problems
in a type-safe, schema-driven manner.
"""

from typing import Any, Dict, List, Optional, Union
from enum import Enum
from pydantic import BaseModel, Field, validator


class VariableType(str, Enum):
    """Types of optimization variables."""
    CONTINUOUS = "continuous"
    INTEGER = "integer"
    CATEGORICAL = "categorical"
    BINARY = "binary"


class ObjectiveType(str, Enum):
    """Types of optimization objectives."""
    MINIMIZE = "minimize"
    MAXIMIZE = "maximize"


class ConstraintType(str, Enum):
    """Types of constraints."""
    EQUALITY = "equality"
    INEQUALITY = "inequality"
    BOUND = "bound"


class VariableSchema(BaseModel):
    """Schema definition for an optimization variable."""
    
    name: str = Field(..., description="Name of the variable")
    type: VariableType = Field(..., description="Type of the variable")
    bounds: Optional[tuple[float, float]] = Field(None, description="Lower and upper bounds for continuous/integer variables")
    categories: Optional[List[str]] = Field(None, description="Categories for categorical variables")
    default: Optional[Union[float, int, str]] = Field(None, description="Default value")
    description: Optional[str] = Field(None, description="Description of the variable")
    
    @validator('bounds')
    def validate_bounds(cls, v, values):
        if values.get('type') in [VariableType.CONTINUOUS, VariableType.INTEGER] and v is None:
            raise ValueError(f"Bounds required for {values['type']} variables")
        if v is not None and len(v) != 2:
            raise ValueError("Bounds must be a tuple of (lower, upper)")
        if v is not None and v[0] >= v[1]:
            raise ValueError("Lower bound must be less than upper bound")
        return v
    
    @validator('categories')
    def validate_categories(cls, v, values):
        if values.get('type') == VariableType.CATEGORICAL and (v is None or len(v) == 0):
            raise ValueError("Categories required for categorical variables")
        return v


class ConstraintSchema(BaseModel):
    """Schema definition for optimization constraints."""
    
    name: str = Field(..., description="Name of the constraint")
    type: ConstraintType = Field(..., description="Type of constraint")
    expression: str = Field(..., description="Mathematical expression or code for the constraint")
    bounds: Optional[tuple[float, float]] = Field(None, description="Bounds for inequality constraints")
    description: Optional[str] = Field(None, description="Description of the constraint")


class ObjectiveSchema(BaseModel):
    """Schema definition for optimization objectives."""
    
    name: str = Field(..., description="Name of the objective")
    type: ObjectiveType = Field(..., description="Minimize or maximize")
    expression: str = Field(..., description="Mathematical expression or code for the objective")
    weight: float = Field(1.0, description="Weight for multi-objective optimization")
    description: Optional[str] = Field(None, description="Description of the objective")


class SystemSchema(BaseModel):
    """Schema definition for the system being optimized."""
    
    name: str = Field(..., description="Name of the system")
    description: Optional[str] = Field(None, description="Description of the system")
    variables: List[VariableSchema] = Field(..., description="System variables")
    objectives: List[ObjectiveSchema] = Field(..., description="Optimization objectives")
    constraints: Optional[List[ConstraintSchema]] = Field([], description="System constraints")
    simulation_code: Optional[str] = Field(None, description="Python code for simulation")
    simulation_file: Optional[str] = Field(None, description="Path to simulation file")
    parameters: Optional[Dict[str, Any]] = Field({}, description="Additional system parameters")


class AlgorithmConfig(BaseModel):
    """Configuration for optimization algorithms."""
    
    name: str = Field(..., description="Algorithm name")
    parameters: Dict[str, Any] = Field({}, description="Algorithm-specific parameters")
    max_iterations: Optional[int] = Field(100, description="Maximum number of iterations")
    tolerance: Optional[float] = Field(1e-6, description="Convergence tolerance")
    seed: Optional[int] = Field(None, description="Random seed for reproducibility")


class OptimizationSchema(BaseModel):
    """Complete schema for an optimization problem."""
    
    name: str = Field(..., description="Name of the optimization problem")
    description: Optional[str] = Field(None, description="Description of the problem")
    system: SystemSchema = Field(..., description="System to be optimized")
    algorithm: AlgorithmConfig = Field(..., description="Algorithm configuration")
    output_path: Optional[str] = Field(None, description="Path for output files")
    
    class Config:
        schema_extra = {
            "example": {
                "name": "Example Optimization",
                "description": "A simple optimization problem",
                "system": {
                    "name": "Simple System",
                    "variables": [
                        {
                            "name": "x1",
                            "type": "continuous",
                            "bounds": [-5.0, 5.0]
                        }
                    ],
                    "objectives": [
                        {
                            "name": "minimize_f",
                            "type": "minimize",
                            "expression": "x1**2 + 2*x1 + 1"
                        }
                    ]
                },
                "algorithm": {
                    "name": "scipy_minimize",
                    "parameters": {"method": "BFGS"}
                }
            }
        }