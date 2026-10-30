# Aegis Agent

A Python agent application using a `src` layout.

## Project structure

```text
src/aegis/    Application package
tests/        Test suite
```

## Run

```bash
python -m aegis.main
```

For local development, create a virtual environment and install the package in editable mode:

```bash
python -m pip install -e .
```











Define the responsibilities
Component	Responsibility	Backend analogy
Agent	Runs the investigation loop	Application service
Planner	Produces an investigation plan	Business planning component
ToolRegistry	Finds tools, validates arguments, executes them	Dispatcher plus validated service calls
ToolPolicy	Allows or rejects tool execution	Authorization/policy layer
RAG service	Retrieves relevant runbooks	Search service
MemoryRepository	Persists past incidents	Repository / DAO
Evaluation	Measures agent quality	Automated test and quality gates