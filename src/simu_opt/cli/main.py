"""
Command-line interface for simu-opt.

This module provides the main CLI entry point using Typer for a modern
command-line experience with rich output formatting.
"""

import json
import sys
from pathlib import Path
from typing import Optional, List

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.syntax import Syntax
from rich import print as rprint

from ..core.optimizer import Optimizer, OptimizerError
from ..schemas.schema import OptimizationSchema
from ..algorithms.base import AlgorithmRegistry

app = typer.Typer(
    name="simu-opt",
    help="Simu-Opt: A modular, schema-driven optimization framework",
    rich_markup_mode="rich"
)
console = Console()


@app.command()
def optimize(
    schema_file: str = typer.Argument(..., help="Path to optimization schema file (JSON or YAML)"),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="Output file for results"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable verbose output"),
):
    """
    Run optimization from a schema file.
    
    The schema file should define the optimization problem including variables,
    objectives, constraints, and algorithm configuration.
    """
    try:
        if verbose:
            console.print(f"[bold blue]Loading schema from:[/bold blue] {schema_file}")
        
        # Load and validate schema
        optimizer = Optimizer.from_schema_file(schema_file)
        
        if verbose:
            console.print("[bold green]Schema loaded successfully[/bold green]")
            
            # Display system summary
            system = optimizer.schema.system
            console.print(f"\n[bold]System:[/bold] {system.name}")
            console.print(f"[bold]Variables:[/bold] {len(system.variables)}")
            console.print(f"[bold]Objectives:[/bold] {len(system.objectives)}")
            console.print(f"[bold]Constraints:[/bold] {len(system.constraints or [])}")
            console.print(f"[bold]Algorithm:[/bold] {optimizer.schema.algorithm.name}")
        
        # Run optimization
        console.print("\n[bold yellow]Running optimization...[/bold yellow]")
        
        with console.status("[bold green]Optimizing...") as status:
            result = optimizer.optimize()
        
        # Display results
        if result.success:
            console.print("\n[bold green][SUCCESS] Optimization completed successfully![/bold green]")
            
            # Create results table
            table = Table(title="Optimization Results", show_header=True)
            table.add_column("Metric", style="cyan")
            table.add_column("Value", style="magenta")
            
            table.add_row("Status", "[SUCCESS]")
            table.add_row("Objective Value", f"{result.fun:.6e}")
            table.add_row("Iterations", str(result.nit))
            table.add_row("Function Evaluations", str(result.nfev))
            
            console.print(table)
            
            # Display solution
            console.print("\n[bold]Optimal Solution:[/bold]")
            system = optimizer.schema.system
            for i, var in enumerate(system.variables):
                if i < len(result.x):
                    value = result.x[i]
                    if var.type.value == "integer":
                        value = int(round(value))
                    elif var.type.value == "binary":
                        value = bool(round(value))
                    console.print(f"  {var.name}: {value}")
            
            # Save results if output file specified
            if output:
                results_dict = {
                    "success": result.success,
                    "message": result.message,
                    "objective_value": result.fun,
                    "solution": result.x.tolist(),
                    "iterations": result.nit,
                    "function_evaluations": result.nfev,
                    "convergence_history": result.convergence_history,
                }
                
                with open(output, 'w') as f:
                    json.dump(results_dict, f, indent=2)
                
                console.print(f"\n[bold green]Results saved to:[/bold green] {output}")
        
        else:
            console.print(f"\n[bold red][FAILED] Optimization failed:[/bold red] {result.message}")
            sys.exit(1)
    
    except OptimizerError as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]Unexpected error:[/bold red] {e}")
        if verbose:
            console.print_exception()
        sys.exit(1)


@app.command()
def validate(
    schema_file: str = typer.Argument(..., help="Path to optimization schema file"),
):
    """
    Validate an optimization schema file.
    """
    try:
        console.print(f"[bold blue]Validating schema:[/bold blue] {schema_file}")
        
        # Load schema
        optimizer = Optimizer()
        optimizer.load_schema_file(schema_file)
        
        # Validate
        errors = optimizer.validate_schema(optimizer.schema)
        
        if not errors:
            console.print("[bold green][SUCCESS] Schema is valid![/bold green]")
        else:
            console.print(f"[bold red][FAILED] Schema validation failed with {len(errors)} error(s):[/bold red]")
            for i, error in enumerate(errors, 1):
                console.print(f"  {i}. {error}")
            sys.exit(1)
    
    except Exception as e:
        console.print(f"[bold red]Error validating schema:[/bold red] {e}")
        sys.exit(1)


@app.command()
def algorithms():
    """
    List available optimization algorithms.
    """
    console.print("[bold]Available Optimization Algorithms[/bold]\n")
    
    available_algorithms = AlgorithmRegistry.list_algorithms()
    
    for algo_name in available_algorithms:
        try:
            info = AlgorithmRegistry.get_algorithm_info(algo_name)
            
            # Create panel for each algorithm
            content = []
            content.append(f"[bold cyan]Name:[/bold cyan] {info['name']}")
            
            if info.get('description'):
                content.append(f"[bold cyan]Description:[/bold cyan] {info['description']}")
            
            content.append(f"[bold cyan]Supports Constraints:[/bold cyan] {'Yes' if info['supports_constraints'] else 'No'}")
            content.append(f"[bold cyan]Multi-Objective:[/bold cyan] {'Yes' if info['supports_multi_objective'] else 'No'}")
            
            panel = Panel(
                "\n".join(content),
                title=f"[bold]{algo_name}[/bold]",
                border_style="blue"
            )
            console.print(panel)
            
        except Exception as e:
            console.print(f"[red]Error getting info for {algo_name}: {e}[/red]")


@app.command()
def create_example(
    output_file: str = typer.Argument("example_optimization.json", help="Output file for example schema"),
    problem_type: str = typer.Option("simple", "--type", "-t", help="Type of example (simple, constrained, multi_var)")
):
    """
    Create an example optimization schema file.
    """
    examples = {
        "simple": {
            "name": "Simple Quadratic Optimization",
            "description": "Minimize a simple quadratic function",
            "system": {
                "name": "Quadratic System",
                "description": "f(x) = (x-2)^2 + 1",
                "variables": [
                    {
                        "name": "x",
                        "type": "continuous",
                        "bounds": [-10.0, 10.0],
                        "description": "Input variable"
                    }
                ],
                "objectives": [
                    {
                        "name": "minimize_quadratic",
                        "type": "minimize",
                        "expression": "(x - 2)**2 + 1"
                    }
                ]
            },
            "algorithm": {
                "name": "scipy_minimize",
                "parameters": {"method": "BFGS"},
                "max_iterations": 1000,
                "tolerance": 1e-6
            }
        },
        
        "constrained": {
            "name": "Constrained Optimization",
            "description": "Minimize with constraints",
            "system": {
                "name": "Constrained System",
                "variables": [
                    {"name": "x", "type": "continuous", "bounds": [-5.0, 5.0]},
                    {"name": "y", "type": "continuous", "bounds": [-5.0, 5.0]}
                ],
                "objectives": [
                    {
                        "name": "minimize_distance",
                        "type": "minimize",
                        "expression": "x**2 + y**2"
                    }
                ],
                "constraints": [
                    {
                        "name": "constraint1",
                        "type": "inequality",
                        "expression": "x + y - 1"
                    }
                ]
            },
            "algorithm": {
                "name": "scipy_minimize",
                "parameters": {"method": "SLSQP"},
                "max_iterations": 1000
            }
        },
        
        "multi_var": {
            "name": "Multi-Variable Optimization",
            "description": "Rosenbrock function optimization",
            "system": {
                "name": "Rosenbrock System",
                "variables": [
                    {"name": "x1", "type": "continuous", "bounds": [-2.0, 2.0]},
                    {"name": "x2", "type": "continuous", "bounds": [-2.0, 2.0]}
                ],
                "objectives": [
                    {
                        "name": "rosenbrock",
                        "type": "minimize", 
                        "expression": "100 * (x2 - x1**2)**2 + (1 - x1)**2"
                    }
                ]
            },
            "algorithm": {
                "name": "differential_evolution",
                "parameters": {"population_size": 15},
                "max_iterations": 500
            }
        }
    }
    
    if problem_type not in examples:
        console.print(f"[red]Unknown problem type: {problem_type}[/red]")
        console.print(f"Available types: {list(examples.keys())}")
        sys.exit(1)
    
    example_schema = examples[problem_type]
    
    with open(output_file, 'w') as f:
        json.dump(example_schema, f, indent=2)
    
    console.print(f"[bold green][SUCCESS] Example schema created:[/bold green] {output_file}")
    console.print(f"[bold blue]Problem type:[/bold blue] {problem_type}")
    
    # Display the created schema
    syntax = Syntax(json.dumps(example_schema, indent=2), "json", theme="monokai", line_numbers=True)
    console.print("\n[bold]Generated Schema:[/bold]")
    console.print(syntax)


def main():
    """Main entry point for the CLI."""
    app()


if __name__ == "__main__":
    main()