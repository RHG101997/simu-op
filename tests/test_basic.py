"""
Basic tests for the Simu-Opt framework.
"""

import pytest
import numpy as np
from simu_opt.core.optimizer import Optimizer
from simu_opt.schemas.schema import (
    OptimizationSchema, SystemSchema, VariableSchema, 
    ObjectiveSchema, ConstraintSchema, AlgorithmConfig
)


def test_simple_quadratic_optimization():
    """Test basic quadratic optimization."""
    schema = OptimizationSchema(
        name="Test Quadratic",
        system=SystemSchema(
            name="Test System",
            variables=[
                VariableSchema(
                    name="x",
                    type="continuous",
                    bounds=[-10.0, 10.0]
                )
            ],
            objectives=[
                ObjectiveSchema(
                    name="quadratic",
                    type="minimize",
                    expression="(x - 2)**2 + 1"
                )
            ]
        ),
        algorithm=AlgorithmConfig(
            name="scipy_minimize",
            parameters={"method": "BFGS"}
        )
    )
    
    optimizer = Optimizer.from_schema_dict(schema.model_dump())
    result = optimizer.optimize()
    
    assert result.success
    assert abs(result.x[0] - 2.0) < 1e-3  # Should find minimum at x=2
    assert abs(result.fun - 1.0) < 1e-3   # Minimum value should be 1


def test_constrained_optimization():
    """Test optimization with constraints."""
    schema = OptimizationSchema(
        name="Constrained Test",
        system=SystemSchema(
            name="Constrained System",
            variables=[
                VariableSchema(name="x", type="continuous", bounds=[-5.0, 5.0]),
                VariableSchema(name="y", type="continuous", bounds=[-5.0, 5.0])
            ],
            objectives=[
                ObjectiveSchema(
                    name="distance",
                    type="minimize", 
                    expression="x**2 + y**2"
                )
            ],
            constraints=[
                ConstraintSchema(
                    name="linear",
                    type="inequality",
                    expression="x + y - 1"
                )
            ]
        ),
        algorithm=AlgorithmConfig(
            name="scipy_minimize",
            parameters={"method": "SLSQP"}
        )
    )
    
    optimizer = Optimizer.from_schema_dict(schema.model_dump())
    result = optimizer.optimize()
    
    assert result.success
    # Should find solution near [0.5, 0.5] which satisfies x+y>=1 and minimizes x²+y²
    assert abs(result.x[0] + result.x[1] - 1.0) < 1e-2


def test_differential_evolution():
    """Test differential evolution algorithm."""
    schema = OptimizationSchema(
        name="DE Test",
        system=SystemSchema(
            name="Rosenbrock",
            variables=[
                VariableSchema(name="x1", type="continuous", bounds=[-2.0, 2.0]),
                VariableSchema(name="x2", type="continuous", bounds=[-2.0, 2.0])
            ],
            objectives=[
                ObjectiveSchema(
                    name="rosenbrock",
                    type="minimize",
                    expression="100 * (x2 - x1**2)**2 + (1 - x1)**2"
                )
            ]
        ),
        algorithm=AlgorithmConfig(
            name="differential_evolution",
            parameters={"population_size": 15},
            max_iterations=100,
            seed=42
        )
    )
    
    optimizer = Optimizer.from_schema_dict(schema.model_dump())
    result = optimizer.optimize()
    
    assert result.success
    # Rosenbrock minimum is at [1, 1] with value 0
    assert abs(result.x[0] - 1.0) < 0.1
    assert abs(result.x[1] - 1.0) < 0.1


def test_schema_validation():
    """Test schema validation."""
    optimizer = Optimizer()
    
    # Valid schema
    valid_schema = OptimizationSchema(
        name="Valid",
        system=SystemSchema(
            name="System",
            variables=[VariableSchema(name="x", type="continuous", bounds=[-1, 1])],
            objectives=[ObjectiveSchema(name="obj", type="minimize", expression="x**2")]
        ),
        algorithm=AlgorithmConfig(name="scipy_minimize")
    )
    
    errors = optimizer.validate_schema(valid_schema)
    assert len(errors) == 0
    
    # Invalid schema - missing bounds
    invalid_schema = OptimizationSchema(
        name="Invalid",
        system=SystemSchema(
            name="System",
            variables=[VariableSchema(name="x", type="continuous")],  # Missing bounds
            objectives=[ObjectiveSchema(name="obj", type="minimize", expression="x**2")]
        ),
        algorithm=AlgorithmConfig(name="scipy_minimize")
    )
    
    errors = optimizer.validate_schema(invalid_schema)
    assert len(errors) > 0


def test_algorithm_registry():
    """Test algorithm registry functionality."""
    from simu_opt.algorithms.base import AlgorithmRegistry
    
    algorithms = AlgorithmRegistry.list_algorithms()
    assert "scipy_minimize" in algorithms
    assert "differential_evolution" in algorithms
    
    # Test getting algorithm info
    info = AlgorithmRegistry.get_algorithm_info("scipy_minimize")
    assert "name" in info
    assert "supports_constraints" in info
    assert "supports_multi_objective" in info


if __name__ == "__main__":
    pytest.main([__file__])