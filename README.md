# MAS - Multi-Agent Coding System

A local multi-agent coding system for automatic
generation, review, testing and debugging of
Python object detection code.

## Technologies

- Python
- Ollama
- Qwen3.5:4B
- YOLOv8n
- Pytest

## Agents

- Planner: Creates the execution plan.
- Coder: Generates Python source code.
- Reviewer: Reviews generated code.
- Tester: Analyzes actual test results.
- Debugger: Analyzes errors and suggests corrections.
- Reporter: Generates the final project report.

## Installation

```bash
python -m venv venv
```

Activate the virtual environment on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Install the Ollama model:

```bash
ollama pull qwen3.5:4b
```

## Usage

```bash
python main.py
```

Enter a natural-language instruction for generating
an object detection program.

## Generated Output

The system generates:

sandbox/detect.py

The detect(image_path) function returns a list
of dictionaries containing:

- label
- confidence
- box: [x1, y1, x2, y2]

## Automatic Error Recovery

The system performs syntax validation, code review,
actual testing and automatic debugging.

A maximum of three coding iterations is supported.

## Testing

```bash
python -m pytest tests/test_agents.py tests/test_orchestrator.py tests/test_orchestrator_recovery.py -v
```

## Current Status

- Local Ollama connection verified.
- 21 agent and orchestrator unit tests passed.
- Local object detection verified on a sample image.
- Instructor reference tests pending.
- Full execution isolation pending.


## Docker Sandbox

Build the isolated execution environment:

```bash
docker build -t mas-sandbox:latest .
```

Generated code and tests run inside Docker with:

- Network access disabled
- Read-only project files
- CPU and memory limits
- Execution timeout

## Instructor Reference Test

```bash
python main.py --reference-test test_reference.py
```

Replace test_reference.py with the original
instructor-provided test filename.