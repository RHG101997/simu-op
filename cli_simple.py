#!/usr/bin/env python3
"""
Simple CLI interface for Simu-Opt without Rich formatting (Windows-friendly).
"""

import sys
import json
from pathlib import Path
from simu_opt import Optimizer

def main():
    if len(sys.argv) < 2:
        print("Usage: python cli_simple.py <command> [options]")
        print("Commands:")
        print("  optimize <file>     - Run optimization from schema file")
        print("  algorithms          - List available algorithms")
        print("  validate <file>     - Validate schema file")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "optimize":
        if len(sys.argv) < 3:
            print("Error: Please provide schema file")
            sys.exit(1)
        
        schema_file = sys.argv[2]
        print(f"Loading schema from: {schema_file}")
        
        try:
            optimizer = Optimizer.from_schema_file(schema_file)
            print("Running optimization...")
            
            result = optimizer.optimize()
            
            if result.success:
                print("\n=== OPTIMIZATION SUCCESSFUL ===")
                print(f"Optimal solution: {result.x}")
                print(f"Optimal value: {result.fun:.6f}")
                print(f"Iterations: {result.nit}")
                print(f"Function evaluations: {result.nfev}")
            else:
                print(f"\n=== OPTIMIZATION FAILED ===")
                print(f"Error: {result.message}")
        
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)
    
    elif command == "algorithms":
        from simu_opt.algorithms.base import AlgorithmRegistry
        
        print("Available algorithms:")
        for name in AlgorithmRegistry.list_algorithms():
            info = AlgorithmRegistry.get_algorithm_info(name)
            print(f"  - {name}")
            print(f"    Supports constraints: {info['supports_constraints']}")
            print(f"    Multi-objective: {info['supports_multi_objective']}")
    
    elif command == "validate":
        if len(sys.argv) < 3:
            print("Error: Please provide schema file")
            sys.exit(1)
        
        schema_file = sys.argv[2]
        print(f"Validating schema: {schema_file}")
        
        try:
            optimizer = Optimizer()
            optimizer.load_schema_file(schema_file)
            errors = optimizer.validate_schema(optimizer.schema)
            
            if not errors:
                print("Schema is valid!")
            else:
                print("Validation errors:")
                for i, error in enumerate(errors, 1):
                    print(f"  {i}. {error}")
                sys.exit(1)
        
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)
    
    else:
        print(f"Unknown command: {command}")
        print("Available commands: optimize, algorithms, validate")
        sys.exit(1)

if __name__ == "__main__":
    main()