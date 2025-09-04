// Global state
let currentStep = 1;
let variables = [];
let objectives = [];
let constraints = [];
let algorithms = [];
let currentOptimization = null;

// Initialize the application
document.addEventListener('DOMContentLoaded', function() {
    loadAlgorithms();
    addVariable(); // Add initial variable
    addObjective(); // Add initial objective
    updateProblemSummary();
});

// Step navigation
function nextStep(step) {
    // Hide current step
    document.querySelector(`#content-step-${currentStep}`).classList.add('d-none');
    document.querySelector(`#step-${currentStep}`).classList.remove('active');
    
    // Show new step
    currentStep = step;
    document.querySelector(`#content-step-${currentStep}`).classList.remove('d-none');
    document.querySelector(`#step-${currentStep}`).classList.add('active');
    
    // Update problem summary when reaching step 5
    if (currentStep === 5) {
        updateProblemSummary();
    }
}

// Variable management
function addVariable() {
    const container = document.getElementById('variables-container');
    const index = variables.length;
    
    const variableHtml = `
        <div class="variable-row" data-index="${index}">
            <div class="row">
                <div class="col-md-3">
                    <label class="form-label">Name</label>
                    <input type="text" class="form-control" id="var-name-${index}" value="x${index + 1}" onchange="updateVariable(${index})">
                </div>
                <div class="col-md-2">
                    <label class="form-label">Type</label>
                    <select class="form-select" id="var-type-${index}" onchange="updateVariableType(${index})">
                        <option value="continuous">Continuous</option>
                        <option value="integer">Integer</option>
                        <option value="binary">Binary</option>
                        <option value="categorical">Categorical</option>
                    </select>
                </div>
                <div class="col-md-3" id="var-bounds-${index}">
                    <label class="form-label">Bounds [min, max]</label>
                    <div class="input-group">
                        <input type="number" class="form-control" id="var-min-${index}" value="-10" step="any" onchange="updateVariable(${index})">
                        <input type="number" class="form-control" id="var-max-${index}" value="10" step="any" onchange="updateVariable(${index})">
                    </div>
                </div>
                <div class="col-md-3">
                    <label class="form-label">Description</label>
                    <input type="text" class="form-control" id="var-desc-${index}" onchange="updateVariable(${index})">
                </div>
                <div class="col-md-1">
                    <label class="form-label">&nbsp;</label>
                    <button class="btn btn-outline-danger btn-sm d-block" onclick="removeVariable(${index})">
                        <i class="fas fa-trash"></i>
                    </button>
                </div>
            </div>
        </div>
    `;
    
    container.insertAdjacentHTML('beforeend', variableHtml);
    
    variables.push({
        name: `x${index + 1}`,
        type: 'continuous',
        bounds: [-10, 10],
        description: ''
    });
}

function updateVariableType(index) {
    const type = document.getElementById(`var-type-${index}`).value;
    const boundsContainer = document.getElementById(`var-bounds-${index}`);
    
    if (type === 'binary') {
        boundsContainer.innerHTML = `
            <label class="form-label">Binary (0/1)</label>
            <input type="text" class="form-control" value="Binary" disabled>
        `;
    } else if (type === 'categorical') {
        boundsContainer.innerHTML = `
            <label class="form-label">Categories</label>
            <input type="text" class="form-control" id="var-categories-${index}" placeholder="cat1,cat2,cat3" onchange="updateVariable(${index})">
        `;
    } else {
        boundsContainer.innerHTML = `
            <label class="form-label">Bounds [min, max]</label>
            <div class="input-group">
                <input type="number" class="form-control" id="var-min-${index}" value="-10" step="any" onchange="updateVariable(${index})">
                <input type="number" class="form-control" id="var-max-${index}" value="10" step="any" onchange="updateVariable(${index})">
            </div>
        `;
    }
    
    updateVariable(index);
}

function updateVariable(index) {
    const name = document.getElementById(`var-name-${index}`).value;
    const type = document.getElementById(`var-type-${index}`).value;
    const description = document.getElementById(`var-desc-${index}`)?.value || '';
    
    let varData = { name, type, description };
    
    if (type === 'binary') {
        varData.bounds = [0, 1];
    } else if (type === 'categorical') {
        const categoriesInput = document.getElementById(`var-categories-${index}`)?.value || '';
        varData.categories = categoriesInput.split(',').map(c => c.trim()).filter(c => c);
    } else {
        const min = parseFloat(document.getElementById(`var-min-${index}`)?.value || -10);
        const max = parseFloat(document.getElementById(`var-max-${index}`)?.value || 10);
        varData.bounds = [min, max];
    }
    
    variables[index] = varData;
}

function removeVariable(index) {
    if (variables.length <= 1) {
        alert('At least one variable is required.');
        return;
    }
    
    document.querySelector(`[data-index="${index}"]`).remove();
    variables.splice(index, 1);
    
    // Re-index remaining variables
    const variableRows = document.querySelectorAll('.variable-row');
    variableRows.forEach((row, i) => {
        row.setAttribute('data-index', i);
        // Update IDs and event handlers...
    });
}

// Objective management
function addObjective() {
    const container = document.getElementById('objectives-container');
    const index = objectives.length;
    
    const objectiveHtml = `
        <div class="objective-row" data-index="${index}">
            <div class="row">
                <div class="col-md-3">
                    <label class="form-label">Name</label>
                    <input type="text" class="form-control" id="obj-name-${index}" value="objective_${index + 1}" onchange="updateObjective(${index})">
                </div>
                <div class="col-md-2">
                    <label class="form-label">Type</label>
                    <select class="form-select" id="obj-type-${index}" onchange="updateObjective(${index})">
                        <option value="minimize">Minimize</option>
                        <option value="maximize">Maximize</option>
                    </select>
                </div>
                <div class="col-md-4">
                    <label class="form-label">Expression</label>
                    <input type="text" class="form-control" id="obj-expr-${index}" placeholder="e.g., x1**2 + x2**2" onchange="updateObjective(${index})">
                </div>
                <div class="col-md-2">
                    <label class="form-label">Description</label>
                    <input type="text" class="form-control" id="obj-desc-${index}" onchange="updateObjective(${index})">
                </div>
                <div class="col-md-1">
                    <label class="form-label">&nbsp;</label>
                    <button class="btn btn-outline-danger btn-sm d-block" onclick="removeObjective(${index})">
                        <i class="fas fa-trash"></i>
                    </button>
                </div>
            </div>
        </div>
    `;
    
    container.insertAdjacentHTML('beforeend', objectiveHtml);
    
    objectives.push({
        name: `objective_${index + 1}`,
        type: 'minimize',
        expression: '',
        description: ''
    });
}

function updateObjective(index) {
    objectives[index] = {
        name: document.getElementById(`obj-name-${index}`).value,
        type: document.getElementById(`obj-type-${index}`).value,
        expression: document.getElementById(`obj-expr-${index}`).value,
        description: document.getElementById(`obj-desc-${index}`).value
    };
}

function removeObjective(index) {
    if (objectives.length <= 1) {
        alert('At least one objective is required.');
        return;
    }
    
    document.querySelector(`#objectives-container [data-index="${index}"]`).remove();
    objectives.splice(index, 1);
}

// Constraint management
function addConstraint() {
    const container = document.getElementById('constraints-container');
    const index = constraints.length;
    
    const constraintHtml = `
        <div class="constraint-row" data-index="${index}">
            <div class="row">
                <div class="col-md-3">
                    <label class="form-label">Name</label>
                    <input type="text" class="form-control" id="constr-name-${index}" value="constraint_${index + 1}" onchange="updateConstraint(${index})">
                </div>
                <div class="col-md-2">
                    <label class="form-label">Type</label>
                    <select class="form-select" id="constr-type-${index}" onchange="updateConstraint(${index})">
                        <option value="inequality">Inequality (≥0)</option>
                        <option value="equality">Equality (=0)</option>
                    </select>
                </div>
                <div class="col-md-4">
                    <label class="form-label">Expression</label>
                    <input type="text" class="form-control" id="constr-expr-${index}" placeholder="e.g., x1 + x2 - 1" onchange="updateConstraint(${index})">
                </div>
                <div class="col-md-2">
                    <label class="form-label">Description</label>
                    <input type="text" class="form-control" id="constr-desc-${index}" onchange="updateConstraint(${index})">
                </div>
                <div class="col-md-1">
                    <label class="form-label">&nbsp;</label>
                    <button class="btn btn-outline-danger btn-sm d-block" onclick="removeConstraint(${index})">
                        <i class="fas fa-trash"></i>
                    </button>
                </div>
            </div>
        </div>
    `;
    
    container.insertAdjacentHTML('beforeend', constraintHtml);
    
    constraints.push({
        name: `constraint_${index + 1}`,
        type: 'inequality',
        expression: '',
        description: ''
    });
}

function updateConstraint(index) {
    constraints[index] = {
        name: document.getElementById(`constr-name-${index}`).value,
        type: document.getElementById(`constr-type-${index}`).value,
        expression: document.getElementById(`constr-expr-${index}`).value,
        description: document.getElementById(`constr-desc-${index}`).value
    };
}

function removeConstraint(index) {
    document.querySelector(`#constraints-container [data-index="${index}"]`).remove();
    constraints.splice(index, 1);
}

// Algorithm management
async function loadAlgorithms() {
    try {
        const response = await fetch('/api/algorithms');
        const data = await response.json();
        algorithms = data.algorithms;
        
        const select = document.getElementById('algorithm-select');
        select.innerHTML = '<option value="">Select an algorithm...</option>';
        
        algorithms.forEach(algo => {
            const option = document.createElement('option');
            option.value = algo.name;
            option.textContent = algo.name;
            select.appendChild(option);
        });
    } catch (error) {
        console.error('Error loading algorithms:', error);
    }
}

function updateAlgorithmInfo() {
    const algorithmName = document.getElementById('algorithm-select').value;
    const infoDiv = document.getElementById('algorithm-info');
    
    if (!algorithmName) {
        infoDiv.innerHTML = '';
        return;
    }
    
    const algorithm = algorithms.find(a => a.name === algorithmName);
    if (algorithm) {
        infoDiv.innerHTML = `
            <div class="alert alert-info">
                <strong>${algorithm.name}</strong><br>
                ${algorithm.description || 'No description available'}<br>
                <small>
                    Supports constraints: ${algorithm.supports_constraints ? 'Yes' : 'No'} |
                    Multi-objective: ${algorithm.supports_multi_objective ? 'Yes' : 'No'}
                </small>
            </div>
        `;
    }
}

// Problem summary and validation
function updateProblemSummary() {
    const summaryDiv = document.getElementById('problem-summary');
    if (!summaryDiv) return;
    
    const summary = `
        <p><strong>Variables:</strong> ${variables.length}</p>
        <p><strong>Objectives:</strong> ${objectives.length}</p>
        <p><strong>Constraints:</strong> ${constraints.length}</p>
        <p><strong>Algorithm:</strong> ${document.getElementById('algorithm-select')?.value || 'Not selected'}</p>
    `;
    
    summaryDiv.innerHTML = summary;
}

async function validateProblem() {
    const resultsDiv = document.getElementById('validation-results');
    resultsDiv.innerHTML = '<div class="spinner-border spinner-border-sm"></div> Validating...';
    
    try {
        const schema = buildOptimizationSchema();
        const response = await fetch('/api/validate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(schema)
        });
        
        const result = await response.json();
        
        if (result.valid) {
            resultsDiv.innerHTML = '<div class="alert alert-success"><i class="fas fa-check"></i> Problem is valid!</div>';
        } else {
            resultsDiv.innerHTML = `
                <div class="alert alert-danger">
                    <i class="fas fa-exclamation-triangle"></i> Validation errors:
                    <ul class="mb-0 mt-2">
                        ${result.errors.map(error => `<li>${error}</li>`).join('')}
                    </ul>
                </div>
            `;
        }
    } catch (error) {
        resultsDiv.innerHTML = `<div class="alert alert-danger">Error: ${error.message}</div>`;
    }
}

// Optimization execution
async function runOptimization() {
    const button = document.getElementById('run-button');
    const resultsContainer = document.getElementById('results-container');
    const statusDiv = document.getElementById('optimization-status');
    
    button.disabled = true;
    button.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Running...';
    resultsContainer.style.display = 'block';
    statusDiv.innerHTML = '<div class="status-running"><i class="fas fa-cog fa-spin"></i> Optimization running...</div>';
    
    try {
        const schema = buildOptimizationSchema();
        const response = await fetch('/api/optimize', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(schema)
        });
        
        const result = await response.json();
        currentOptimization = result.optimization_id;
        
        // Poll for results
        pollOptimizationStatus(currentOptimization);
        
    } catch (error) {
        statusDiv.innerHTML = `<div class="status-failed"><i class="fas fa-exclamation-circle"></i> Error: ${error.message}</div>`;
        button.disabled = false;
        button.innerHTML = '<i class="fas fa-play"></i> Run Optimization';
    }
}

async function pollOptimizationStatus(optId) {
    try {
        const response = await fetch(`/api/optimize/${optId}/status`);
        const status = await response.json();
        
        const statusDiv = document.getElementById('optimization-status');
        const resultsDiv = document.getElementById('optimization-results');
        const button = document.getElementById('run-button');
        
        if (status.status === 'completed') {
            if (status.success) {
                statusDiv.innerHTML = '<div class="status-completed"><i class="fas fa-check-circle"></i> Optimization completed successfully!</div>';
                
                // Display results
                resultsDiv.innerHTML = `
                    <div class="row">
                        <div class="col-md-6">
                            <h6>Solution</h6>
                            <table class="table table-sm">
                                ${variables.map((v, i) => 
                                    `<tr><td>${v.name}</td><td>${status.solution[i]?.toFixed(6) || 'N/A'}</td></tr>`
                                ).join('')}
                            </table>
                        </div>
                        <div class="col-md-6">
                            <h6>Metrics</h6>
                            <table class="table table-sm">
                                <tr><td>Objective Value</td><td>${status.objective_value?.toFixed(6)}</td></tr>
                                <tr><td>Iterations</td><td>${status.iterations}</td></tr>
                                <tr><td>Function Evaluations</td><td>${status.function_evaluations}</td></tr>
                            </table>
                        </div>
                    </div>
                `;
            } else {
                statusDiv.innerHTML = `<div class="status-failed"><i class="fas fa-exclamation-circle"></i> Optimization failed: ${status.message}</div>`;
            }
            
            button.disabled = false;
            button.innerHTML = '<i class="fas fa-play"></i> Run Optimization';
            
        } else if (status.status === 'failed') {
            statusDiv.innerHTML = `<div class="status-failed"><i class="fas fa-exclamation-circle"></i> Optimization failed: ${status.error}</div>`;
            button.disabled = false;
            button.innerHTML = '<i class="fas fa-play"></i> Run Optimization';
            
        } else {
            // Still running, poll again
            setTimeout(() => pollOptimizationStatus(optId), 1000);
        }
        
    } catch (error) {
        console.error('Error polling status:', error);
        setTimeout(() => pollOptimizationStatus(optId), 1000);
    }
}

// Schema building
function buildOptimizationSchema() {
    return {
        name: "Web UI Optimization",
        description: "Optimization problem created through web interface",
        system: {
            name: "Web System",
            variables: variables.filter(v => v.name && v.expression !== ''),
            objectives: objectives.filter(o => o.name && o.expression),
            constraints: constraints.filter(c => c.name && c.expression)
        },
        algorithm: {
            name: document.getElementById('algorithm-select').value,
            parameters: {},
            max_iterations: parseInt(document.getElementById('max-iterations').value),
            tolerance: parseFloat(document.getElementById('tolerance').value)
        }
    };
}

// Import/Export functions
async function loadExample() {
    try {
        const response = await fetch('/api/examples?problem_type=simple');
        const example = await response.json();
        loadSchemaFromData(example);
    } catch (error) {
        alert('Error loading example: ' + error.message);
    }
}

function exportSchema() {
    const schema = buildOptimizationSchema();
    const dataStr = JSON.stringify(schema, null, 2);
    const dataUri = 'data:application/json;charset=utf-8,'+ encodeURIComponent(dataStr);
    
    const exportFileDefaultName = 'optimization_schema.json';
    
    const linkElement = document.createElement('a');
    linkElement.setAttribute('href', dataUri);
    linkElement.setAttribute('download', exportFileDefaultName);
    linkElement.click();
}

function importSchema() {
    document.getElementById('import-file-input').click();
}

function handleFileImport(event) {
    const file = event.target.files[0];
    if (!file) return;
    
    const reader = new FileReader();
    reader.onload = function(e) {
        try {
            const schema = JSON.parse(e.target.result);
            loadSchemaFromData(schema);
        } catch (error) {
            alert('Error parsing file: ' + error.message);
        }
    };
    reader.readAsText(file);
}

function loadSchemaFromData(schema) {
    // Clear existing data
    variables = [];
    objectives = [];
    constraints = [];
    
    document.getElementById('variables-container').innerHTML = '';
    document.getElementById('objectives-container').innerHTML = '';
    document.getElementById('constraints-container').innerHTML = '';
    
    // Load variables
    if (schema.system.variables) {
        schema.system.variables.forEach(variable => {
            addVariable();
            const index = variables.length - 1;
            variables[index] = variable;
            
            document.getElementById(`var-name-${index}`).value = variable.name;
            document.getElementById(`var-type-${index}`).value = variable.type;
            if (variable.description) {
                document.getElementById(`var-desc-${index}`).value = variable.description;
            }
            
            updateVariableType(index);
            
            if (variable.bounds && variable.type !== 'binary') {
                document.getElementById(`var-min-${index}`).value = variable.bounds[0];
                document.getElementById(`var-max-${index}`).value = variable.bounds[1];
            }
            if (variable.categories) {
                document.getElementById(`var-categories-${index}`).value = variable.categories.join(', ');
            }
        });
    }
    
    // Load objectives
    if (schema.system.objectives) {
        schema.system.objectives.forEach(objective => {
            addObjective();
            const index = objectives.length - 1;
            objectives[index] = objective;
            
            document.getElementById(`obj-name-${index}`).value = objective.name;
            document.getElementById(`obj-type-${index}`).value = objective.type;
            document.getElementById(`obj-expr-${index}`).value = objective.expression;
            if (objective.description) {
                document.getElementById(`obj-desc-${index}`).value = objective.description;
            }
        });
    }
    
    // Load constraints
    if (schema.system.constraints) {
        schema.system.constraints.forEach(constraint => {
            addConstraint();
            const index = constraints.length - 1;
            constraints[index] = constraint;
            
            document.getElementById(`constr-name-${index}`).value = constraint.name;
            document.getElementById(`constr-type-${index}`).value = constraint.type;
            document.getElementById(`constr-expr-${index}`).value = constraint.expression;
            if (constraint.description) {
                document.getElementById(`constr-desc-${index}`).value = constraint.description;
            }
        });
    }
    
    // Load algorithm
    if (schema.algorithm) {
        document.getElementById('algorithm-select').value = schema.algorithm.name;
        if (schema.algorithm.max_iterations) {
            document.getElementById('max-iterations').value = schema.algorithm.max_iterations;
        }
        if (schema.algorithm.tolerance) {
            document.getElementById('tolerance').value = schema.algorithm.tolerance;
        }
        updateAlgorithmInfo();
    }
    
    alert('Schema loaded successfully!');
}