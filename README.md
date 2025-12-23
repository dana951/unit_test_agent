# Unit Test AI Agent

An AI-powered workflow for automatically generating, reviewing, and validating unit tests for Python projects using the pytest framework.

## Overview

The **Unit Test AI Agent** is a multi-agent system that orchestrates the complete unit test generation lifecycle. It leverages specialized AI agents working in concert to produce unit tests with code coverage, mocking, and adherence to pytest best practices.

### Key Features

- 🤖 **Multi-Agent Architecture**: Specialized agents for import resolution, test generation, code review, test execution, and test result analysis
- 🔄 **Iterative Improvement**: Automatic fixing of failed tests through code review and test execution feedback loops
- 🐳 **Docker-Based Execution**: Isolated test execution environment ensuring reproducibility
- 🎯 **Code Coverage**: Generates tests targeting 100% code coverage
- 🧪 **Mocking**: Use of pytest-mock for dependency isolation
- 🖥️ **Interactive UI**: Gradio-based web interface for easy file selection and workflow execution
- ⚡ **Parallel Processing**: Unit tests for different Python files are generated in parallel for improved efficiency
- 📈 **Reporting**: Analysis reports with attempt tracking showing status, code review attempts, and test run attempts for each file

## Architecture

The system employs two key design patterns:

1. **Router/Orchestrator Pattern**: The `UnitTestManager` orchestrates specialized agents as tools
2. **Evaluator-Optimizer Pattern**: Iterative evaluation and refinement between test generation, code review, and test execution

### System Architecture Diagram

```mermaid
graph LR
    User[Gradio UI] --> Python["Python Code"]
    
    Python -->|Code SetUp| Docker1[Docker<br/>Image<br/>Setup]
    Python --> |WorkFlow Trigger|Manager["<i>Agent</i><br/>Orchestrator"]
    
    Manager -->|Tool| ImportResolver["<i>Agent</i><br/>Import Path<br/>Resolver"]
    
    Manager ==>|Tool<br/>⚡ Parallel: One per File| UnitTestGen["<i>Agent</i><br/>Unit Test<br/>Generator"]
    
    UnitTestGen -->|Tool: Review| CodeReviewer["<i>Agent</i><br/>Code<br/>Reviewer"]
    CodeReviewer -.->|Fix| UnitTestGen
    
    UnitTestGen -->|Tool: Run| TestRunner["<i>Agent</i><br/>Test<br/>Runner"]
    TestRunner --> Docker2[Docker<br/>Execute]
    TestRunner -.->|Fix| UnitTestGen
    
    UnitTestGen -->|Results| Manager
 
    Manager -.->|Handoff| Analyzer["<i>Agent</i><br/>Test<br/>Analyzer"]
    Analyzer -->|Tool| WriteFile[Write Unit<br/>Test Files]
    
    Analyzer -->|Results| Python
    Python -->|Code TearDown| Docker3[Docker<br/>Image<br/>Teardown]
    
    style User fill:#e9d5ff
    style Python fill:#bef264
    style Manager fill:#bfdbfe
    style Analyzer fill:#fbcfe8
    style ImportResolver fill:#ddd6fe
    style UnitTestGen fill:#bae6fd
    style CodeReviewer fill:#fef08a
    style TestRunner fill:#fecaca
    style Docker1 fill:#86efac
    style Docker2 fill:#86efac
    style Docker3 fill:#86efac
    style WriteFile fill:#c4b5fd
```

> **Note**: The diagram shows a single Unit Test Generator for clarity. In practice, multiple Unit Test Generators run in parallel (one per Python file), each with its own Code Reviewer and Test Runner tools.

### Evaluator-Optimizer Pattern Details

The system implements an **Evaluator-Optimizer Pattern** where the Unit Test Generator agent iteratively refines tests through Code Review and Test Execution evaluation loops:

1. **Code Review Evaluator**: Validates code quality, mocking correctness, coverage, pytest best practices
2. **Test Execution Evaluator**: Validates runtime correctness, dependency handling

**Iterative Improvement Flow:**
```
Generate → Review → Fix → Re-review → Execute → Fix → Re-review → Execute → Success
```
> **Note**: Maximum attempt limits (`MAX_ALLOWED_CODE_REVIEW_ATTEMPTS` and `MAX_ALLOWED_TEST_RUN_ATTEMPTS`) are enforced to prevent endless loops and bound the LLM's iterative refinement process. If these limits are reached, the workflow stops to avoid excessive iterations.


## Installation

### Prerequisites

- Python 3.12.0+
- Docker (for test execution)
- `pyproject.toml` (in project root)
- OpenAI API key or compatible LLM provider (must support OpenAI-compatible responses endpoint)

> **Note**: This workflow is designed and tested for modern Python project structures with `pyproject.toml` configuration.

### Setup

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd unit_test_agent
   ```

2. **Create a virtual environment:**
   ```bash
   uv venv --python python3.12
   ```

3. **Install the package (in .venv):**
   ```bash
   uv pip install .
   ```

4. **Configure environment variables:**
   
   You can configure environment variables either by:
   - Creating a `.env` file in your project root
   - Exporting environment variables in your shell
   
   **Note**: If both `.env` file and exported environment variables are present, variables in the `.env` file take precedence (override exported variables).
   
   See `.env.example` for a complete example configuration file.
   
   ### Provider Configuration
   
   The workflow uses two main provider variables that determine which LLM providers to use:
   
   - **`UNIT_TEST_LLM_PROVIDER`**: Determines the LLM provider for the **Unit Test Generator Agent** and **all other agents** (Orchestrator, Import Path Resolver, Test Runner, Test Analyzer) **EXCEPT** the Code Reviewer Agent.
   
   - **`CODE_REVIEW_LLM_PROVIDER`**: Determines the LLM provider **only** for the **Code Reviewer Agent**.
   
   Both variables can be set to the same provider (e.g., both `OPENAI`) or different providers (e.g., `OPENAI` and `GOOGLE`).
   
   ### Required Environment Variables
   
   Based on the providers you set, you must configure the corresponding environment variables:
   
   **For each provider (e.g., `OPENAI`, `GOOGLE`):**
   - `{PROVIDER}_API_KEY`: API key for the provider (required)
   - `{PROVIDER}_MODEL`: Model identifier (required)
   - `{PROVIDER}_BASE_URL`: Base URL (required for non-OpenAI providers only)

   **Optional Environment Variables:**
   - `MAX_ALLOWED_CODE_REVIEW_ATTEMPTS`: Maximum number of code review iterations (default: 5)
   - `MAX_ALLOWED_TEST_RUN_ATTEMPTS`: Maximum number of test run iterations (default: 3)

   **Important**: 
   - For **OpenAI**, `BASE_URL` is **not required** (it's automatically set)
   - For **other providers** (e.g., Google/Gemini), you must provide `BASE_URL` that points to an OpenAI-compatible responses endpoint
   - The provider name in environment variables must be **uppercase** (e.g., `OPENAI`, `GOOGLE`)
   
   ### Configuration Examples
   
   **Example 1: Both providers set to OpenAI**
   ```bash
   UNIT_TEST_LLM_PROVIDER=OPENAI
   CODE_REVIEW_LLM_PROVIDER=OPENAI
   
   OPENAI_API_KEY="sk-your-api-key-here"
   OPENAI_MODEL="gpt-4o-mini"
   # BASE_URL not required for OpenAI
   ```
   
   **Example 2: Unit Test Generator uses OpenAI, Code Reviewer uses Google**
   ```bash
   UNIT_TEST_LLM_PROVIDER=OPENAI
   CODE_REVIEW_LLM_PROVIDER=GOOGLE
   
   # OpenAI configuration (for Unit Test Generator and other agents)
   OPENAI_API_KEY="sk-your-api-key-here"
   OPENAI_MODEL="gpt-4o-mini"
   
   # Google/Gemini configuration (for Code Reviewer only)
   GEMINI_API_KEY="your-gemini-api-key-here"
   GEMINI_MODEL="gemini-2.5-pro"
   GEMINI_BASE_URL="https://generativelanguage.googleapis.com/v1beta/openai/"
   ```

## Usage

### Command Line Interface

Launch the interactive web UI:

```bash
testai [--env-file .env] [--verbose] /path/to/your/project_root 
```

**Options:**
- `--env-file, -e`: Path to environment file (optional)
- `--verbose, -v`: Enable debug logging

### Example Project

The repository includes an example project under `examples/my-project/` that you can use to experiment with the agent:

```bash
testai ./examples/my-project -e ./examples/my-project/.env
```
<img width="1824" height="871" alt="image" src="https://github.com/user-attachments/assets/c805e9da-bf25-4905-9433-2a97c312ae9f" />

### Workflow Steps

1. **Launch the UI**: The command opens a web interface at `http://127.0.0.1:7860`
2. **Select Files**: Use the interactive file tree to select Python files for test generation. **Note**: Only `.py` files are displayed in the tree, and only folders containing `.py` files are shown.
3. **Generate Tests**: Click "🚀 Generate Unit Tests" to start the workflow
4. **Review Results**: View the report showing:
   - Test generation status for each file
   - Number of code review attempts
   - Number of test run attempts
   - Final test file name

## Agent Roles & Responsibilities

### Unit Test Manager (Orchestrator)
- **Role**: Central coordinator for the entire workflow
- **Responsibilities**:
  - Orchestrating Python import path resolution
  - Coordinating parallel test generation for multiple files (one unit test agent per Python file)
  - Handing off results to the analyzer agent
- **Tools**: 
  - File reading
  - Import path resolver
  - Unit test generator
  - Handoff to analyzer agent

### Import Path Resolver Agent
- **Role**: Determines correct Python import paths for test files
- **Responsibilities**:
  - Analyzing project structure
  - Mapping Python files to their corresponding Python import paths
  - Ensuring test files can correctly import source modules
- **Tools**: Project structure builder

### Unit Test Generator Agent
- **Role**: Generates unit tests
- **Responsibilities**:
  - Designing test suites
  - Generating pytest-compatible test code
  - Iteratively fixing tests based on feedback
  - Coordinating code review and test execution
- **Tools**: Code reviewer, test runner

### Unit Test Code Reviewer Agent
- **Role**: Evaluates test code quality
- **Responsibilities**:
  - Reviewing code for best practices
  - Validating mocking correctness
  - Ensuring 100% code coverage
  - Checking pytest feature usage
- **Evaluation Criteria**: Code quality, mocking, coverage, correctness, efficiency

### Unit Test Runner Agent
- **Role**: Executes tests in isolated Docker environment
- **Responsibilities**:
  - Running pytest test suites
  - Capturing test results
  - Reporting failures with full tracebacks
- **Tools**: Docker test execution

### Unit Test Analyzer Agent (Handoff)
- **Role**: Final analysis and file persistence
- **Responsibilities**:
  - Analyzing all test generation results
  - Saving successful test files to output directory
  - Generating analysis reports
- **Tools**: File writing

## Project Structure

```
unit_test_agent/
├── src/
│   └── unit_test_agent/
│       ├── agents/
│       │   ├── models.py          # Pydantic models for Structured Agent Output
│       │   ├── prompts.py         # System prompts for all agents
│       │   ├── tools.py           # Function tools for agents
│       │   ├── unit_test_manager.py  # Orchestrator agent
│       │   └── memory.py          # Attempt tracking state (Code Review & Test Run attempts)
│       ├── services/
│       │   └── docker_client.py   # Docker SDK wrapper for image/container operations
│       ├── workflow.py            # Workflow orchestration (unit test image lifecycle management, unit test generation)
│       ├── cli.py                 # Command-line interface
│       ├── ui.py                  # Gradio web interface
│       ├── utils.py               # Utility functions
│       ├── logger.py              # Logging configuration
│       └── Dockerfile.unit-test   # Multi-stage Dockerfile for test execution environment
├── examples/
│   └── my-project/                # Example project for experimentation
├── pyproject.toml                 # Package configuration
└── README.md                      # This file
```


## Output

Generated test files are saved to the `tests/` directory located directly under your project root. If the `tests/` directory does not exist, it will be created automatically. Each test file follows pytest conventions:

- File naming: `test_<original_filename>.py`
- Test class structure with test methods
- Mocking using pytest-mock
- Type hints and docstrings
- 100% code coverage target

## Implementation Details

This section provides technical details about the system's implementation, focusing on Docker architecture, package management, and the AI agent framework.

### Docker Image Lifecycle Management

Docker image creation and teardown are handled by Python code (not by AI agents) since these operations are purely mechanical with no decision-making requirements. The workflow follows a three-stage process:

#### Stage 1: Base Image Creation
A base image is built from `Dockerfile.unit-test` containing:
- Base Python image (configurable, default: `python:3.12-alpine3.23`)
- `uv` package manager (via multi-stage build)
- Pre-installed pytest and pytest-mock in a virtual environment
- Entrypoint script for container initialization

#### Stage 2: Project-Specific Image Creation
1. A container is created from the base image with the project root bind-mounted to `/project_root`
2. The container's entrypoint script installs the project package using `uv pip install /project_root`
3. The container is committed to create the final unit test image
4. The temporary container and base image are cleaned up

#### Stage 3: Test Execution
The unit test image is used to execute generated tests in isolated containers, ensuring:
- Clean, reproducible environments - each unit test test file execution starts fresh with no state pollution
- Network isolation (--network none) and non-root user to prevent malicious/untrusted LLM-generated code from compromising the host


### Docker Layer Caching Strategy

The Dockerfile is designed to leverage Docker's layer caching mechanism:

- **Base layers** (Python base image, uv binary, pytest/pytest-mock installation) are cached and reused across workflow runs
- **Project-specific layer** (project package installation) is created fresh for each workflow execution
- This design enables fast unit test image creation when pytest/uv versions remain unchanged, allowing efficient re-execution of test generation workflows

> **CI/CD Best Practice**: In CI/CD environments, consider pre-building the unit test **base** image (Stages 1-2) in a separate pipeline/process and pushing it to a Docker registry. The workflow can then pull the pre-built image by tag instead of building it on-the-fly. This approach:
- Reduces workflow execution time
- Allows versioning of test environments (e.g., `unit-test-agent:v1.0.0`)

### Package Management with `uv`

The system uses [`uv`](https://github.com/astral-sh/uv) for Python package management instead of traditional `pip`:

- **Performance**: `uv` is significantly faster than `pip` for package installation
- **Virtual Environment Management**: `uv` automatically creates and manages virtual environments
- **Reliability**: More robust dependency resolution and installation process
- **Multi-stage Docker Build**: The `uv` binary is copied from a distroless image in a multi-stage build, avoiding dependency on system package managers  (pip, apk, etc.) that may vary across base images


### OpenAI Agents SDK Framework

The system is built on the [OpenAI Agents SDK](https://github.com/openai/openai-agents-python), which provides:

- **Agent-as-Tool Pattern**: Specialized agents are converted to tools that can be invoked by the orchestrator
- **Structured Output**: Pydantic models enforce type-safe agent responses
- **Handoff Mechanism**: Seamless transfer of control between agents with data filtering and transformation
- **Tool System**: Function tools enable agents to interact with the system (file I/O, Docker operations, etc.)


## Limitations & Future Improvements

### Current Limitations

1. **In-Memory State Management**: Code review and test run attempt tracking uses simple in-memory state. 

2. **Import Path Resolution**: The Import Path Resolver is a single point of failure. If it generates incorrect import paths, all generated tests will fail. No validation mechanism currently exists to catch these errors early.

3. **Base Image & Pytest Version Configuration**: The base Python image and Pytest and pytest-mock versions are hardcoded. No mechanism exists yet to:
   - Specify versions via CLI and/or Environment variables
   - Read versions from `pyproject.toml` under `[dev]` or a dedicated `[unit-test-agent]` section
   - Propagate version information to agent system prompts

4. **Local Docker Only**: The system requires Docker client and Docker engine on the same host (bind mount python root project to the "base container" for project installation in a virtual environment). Remote Docker hosts are currently not supported.

### Future Improvements

1. **Memory MCP Server Integration**: Migrate attempt tracking to a Memory MCP Server for persistent state management during workflow run.

2. **Import Path Validation**: Add validation mechanisms to verify import paths before test generation, catching errors early in the workflow (fail fast).

3. **Base Image & Pytest Version Management**: 
   - Support reading pytest/pytest-mock versions from `pyproject.toml`
   - Add CLI flags to override versions and/or Environment variables
   - Propagate version information to unit test generator agent system prompts to ensure generated tests use the correct versions

4. **Remote Docker Support**: Support remote Docker hosts by:
   - Send build context instead of bind mount project root when run the "base" container 
   - Configuring Docker client to connect to remote Docker daemon

5. **CI/CD Integration**: Enhance CLI interface for automation-friendly usage in CI/CD pipelines (non-interactive mode; no web interface).


## Tested With

This section documents the LLM providers and models that have been tested with this system.

### OpenAI

- **Model**: `gpt-4o-mini`
- **Status**: ✅ Tested and verified
- **Use Case**: Unit Test Generator, Import Path Resolver, Test Runner, Test Analyzer, Orchestrator

### Google/Gemini

- **Status**: ⏳ Pending testing
- **Expected Use Case**: Code Reviewer (when `CODE_REVIEW_LLM_PROVIDER=GOOGLE`)

---

## Known Issues

### Docker SDK Heredocs Support

**Issue**: Docker SDK version 7.1.0 has a known issue with heredocs in Dockerfiles.

- **Reference**: [docker/docker-py#3246](https://github.com/docker/docker-py/issues/3246)
- **Impact**: Heredocs syntax (`<<EOF ... EOF`) in Dockerfiles is not properly supported
- **Workaround**: The Dockerfile uses `echo` commands to create the entrypoint script instead of heredocs

---

## License

MIT License - see LICENSE file for details

## Author

Dana Re

---

**Built with**: OpenAI Agents SDK, pytest, pytest-mock, Gradio, Docker, uv