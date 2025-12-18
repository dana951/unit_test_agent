# Unit Test AI Agent

An intelligent AI-powered workflow for automatically generating, reviewing, and validating unit tests for Python projects using the pytest framework.

> **Note**: This workflow is designed and tested for modern Python project structures with `pyproject.toml` configuration.

## Overview

The **Unit Test AI Agent** is a sophisticated multi-agent system that orchestrates the complete unit test generation lifecycle. It leverages specialized AI agents working in concert to produce high-quality, production-ready unit tests with comprehensive code coverage, proper mocking, and adherence to pytest best practices.

### Key Features

- 🤖 **Multi-Agent Architecture**: Specialized agents for import resolution, test generation, code review, and test execution
- 🔄 **Iterative Improvement**: Automatic fixing of failed tests through code review and test execution feedback loops
- 🐳 **Docker-Based Execution**: Isolated test execution environment ensuring reproducibility
- 🎯 **Comprehensive Coverage**: Generates tests targeting 100% code coverage
- 🧪 **Smart Mocking**: Intelligent use of pytest-mock for proper dependency isolation
- 🖥️ **Interactive UI**: Gradio-based web interface for easy file selection and workflow execution
- 📈 **Detailed Reporting**: Complete analysis reports with attempt tracking and status monitoring

## Architecture

The system employs two key design patterns:

1. **Routes/Orchestrator Pattern**: The `UnitTestManager` orchestrates specialized agents as tools
2. **Evaluator Pattern**: Iterative evaluation and refinement between test generation, code review, and test execution

### System Architecture Diagram

```mermaid
graph TB
    subgraph "User Interface Layer"
        UI[Gradio Web UI]
    end
    
    subgraph "Workflow Orchestration"
        WF[Workflow]
        MA[Unit Test Manager Agent<br/>Orchestrator]
    end
    
    subgraph "Specialized Agents"
        IPR[Import Path Resolver Agent]
        UTG[Unit Test Generator Agent]
        UTR[Unit Test Runner Agent]
        UTCR[Unit Test Code Reviewer Agent]
        UTA[Unit Test Analyzer Agent<br/>Handoff Agent]
    end
    
    subgraph "Tools & Infrastructure"
        DOCKER[Docker Image Management]
        FILE[File Operations]
        PROJ[Project Structure Builder]
    end
    
    UI -->|Select Files| WF
    WF -->|Orchestrate| MA
    MA -->|Tool: Import Path Resolution| IPR
    MA -->|Tool: Test Generation| UTG
    MA -->|Setup/Teardown| DOCKER
    MA -->|File Operations| FILE
    IPR -->|Tool| PROJ
    UTG -->|Tool: Code Review| UTCR
    UTG -->|Tool: Test Execution| UTR
    UTR -->|Docker Execution| DOCKER
    MA -->|Handoff: Final Analysis| UTA
    UTA -->|Save Tests| FILE
```

### Agent Workflow Diagram

```mermaid
sequenceDiagram
    participant User
    participant Manager as Unit Test Manager
    participant IPR as Import Path Resolver
    participant UTG as Unit Test Generator
    participant UTCR as Code Reviewer
    participant UTR as Test Runner
    participant UTA as Test Analyzer
    participant Docker
    
    User->>Manager: Select Python Files
    Manager->>Docker: Create Docker Image (Setup)
    Docker-->>Manager: Image ID
    
    Manager->>IPR: Resolve Python Import Paths
    IPR-->>Manager: Import Paths
    
    par Parallel Execution for Multiple Files
        Manager->>UTG: Generate Unit Tests (File 1)
        Manager->>UTG: Generate Unit Tests (File 2)
        Manager->>UTG: Generate Unit Tests (File N)
    end
    
    loop For Each Python File
        UTG->>UTG: Design & Generate Tests
        
        loop Code Review Loop
            UTG->>UTCR: Review Test Code
            UTCR-->>UTG: Review Results
            alt Code Review Failed
                UTG->>UTG: Fix Issues
            end
        end
        
        loop Test Execution Loop
            UTG->>UTR: Run Tests
            UTR->>Docker: Execute in Container
            Docker-->>UTR: Test Results
            UTR-->>UTG: Execution Report
            alt Tests Failed
                UTG->>UTG: Fix Failed Tests
                UTG->>UTCR: Re-review Fixed Code
            end
        end
        
        UTG-->>Manager: Test Generation Result
    end
    
    Manager->>Docker: Remove Docker Image (Teardown)
    Manager->>UTA: Handoff All Results
    UTA->>UTA: Analyze Results
    UTA->>UTA: Save Test Files
    UTA-->>Manager: Analysis Report
    Manager-->>User: Final Results
```

### Evaluator Pattern Detail

The system implements an **Evaluator-Optimized Pattern** where the Unit Test Generator agent iteratively improves test quality through two evaluation loops:

```mermaid
graph LR
    subgraph "Code Review Loop"
        UTG1[Unit Test Generator] -->|Generate Tests| UTCR[Code Reviewer]
        UTCR -->|Review Issues| UTG1
        UTG1 -->|Fix Issues| UTG1
        UTCR -->|Pass| EXEC[Test Execution]
    end
    
    subgraph "Test Execution Loop"
        EXEC -->|Run Tests| UTR[Test Runner]
        UTR -->|Test Failures| UTG2[Unit Test Generator]
        UTG2 -->|Fix Tests| UTCR2[Code Reviewer]
        UTCR2 -->|Re-review| EXEC
        UTR -->|All Pass| SUCCESS[Success]
    end
```

**Evaluation Criteria:**
- **Code Review**: Code quality, mocking correctness, coverage, pytest best practices
- **Test Execution**: Runtime correctness, test logic validation, dependency handling

## Installation

### Prerequisites

- Python 3.8+
- Docker (for test execution)
- OpenAI API key or compatible LLM provider (must support OpenAI-compatible responses endpoint)

### Setup

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd unit_test_agent
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install the package:**
   ```bash
   pip install .
   ```

4. **Configure environment variables:**
   
   You can configure environment variables either by:
   - Creating a `.env` file in your project root
   - Exporting environment variables in your shell
   
   **Note**: If both `.env` file and exported environment variables are present, variables in the `.env` file take precedence (override exported variables).
   
   Create a `.env` file with the following structure:
   
   ```bash
   # Unit Test Generation Provider Configuration
   UNIT_TEST_PROVIDER=openai
   UNIT_TEST_PROVIDER_MODEL=gpt-4
   UNIT_TEST_PROVIDER_API_KEY=your-api-key-here
   # For OpenAI, BASE_URL is not required
   
   # Code Review Provider Configuration (Example: Gemini)
   CODE_REVIEW_PROVIDER=gemini
   CODE_REVIEW_PROVIDER_MODEL=gemini-pro
   CODE_REVIEW_PROVIDER_API_KEY=your-gemini-api-key-here
   CODE_REVIEW_PROVIDER_BASE_URL=https://generativelanguage.googleapis.com/v1beta
   
   # Optional: Maximum Attempts Configuration
   MAX_ALLOWED_CODE_REVIEW_ATTEMPTS=5
   MAX_ALLOWED_TEST_RUN_ATTEMPTS=3
   ```
   
   **Important**: For providers other than OpenAI, you must:
   - Provide the `BASE_URL` that points to an OpenAI-compatible responses endpoint
   - Ensure the provider supports OpenAI-compatible API responses
   
   The environment variable naming pattern is: `{PROVIDER_NAME}_MODEL`, `{PROVIDER_NAME}_API_KEY`, and `{PROVIDER_NAME}_BASE_URL` (where `PROVIDER_NAME` is the uppercase version of your provider name).

## Usage

### Command Line Interface

Launch the interactive web UI:

```bash
testai --project-root /path/to/your/project [--env-file .env] [--verbose]
```

**Options:**
- `--project-root, -p`: Path to your Python project root (required)
- `--env-file, -e`: Path to environment file (optional)
- `--verbose, -v`: Enable debug logging

### Example Project

The repository includes an example project under `examples/my-project/` that you can use to experiment with the agent:

```bash
testai --project-root examples/my-project
```

### Workflow Steps

1. **Launch the UI**: The command opens a web interface at `http://127.0.0.1:7860`
2. **Select Files**: Use the interactive file tree to select Python files for test generation. **Note**: Only `.py` files are displayed in the tree, and only folders containing `.py` files are shown.
3. **Generate Tests**: Click "🚀 Generate Unit Tests" to start the workflow
4. **Review Results**: View the comprehensive report showing:
   - Test generation status for each file
   - Number of code review attempts
   - Number of test run attempts
   - Final test file locations

## Agent Roles & Responsibilities

### Unit Test Manager (Orchestrator)
- **Role**: Central coordinator for the entire workflow
- **Responsibilities**:
  - Docker image lifecycle management (setup/teardown)
  - Orchestrating Python import path resolution
  - Coordinating parallel test generation for multiple files (one unit test agent per Python file)
  - Handing off results to the analyzer agent
- **Tools**: 
  - Docker operations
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
- **Role**: Generates high-quality unit tests
- **Responsibilities**:
  - Designing comprehensive test suites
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
  - Capturing comprehensive test results
  - Reporting failures with full tracebacks
- **Tools**: Docker test execution

### Unit Test Analyzer Agent (Handoff)
- **Role**: Final analysis and file persistence
- **Responsibilities**:
  - Analyzing all test generation results
  - Saving successful test files to output directory
  - Generating comprehensive analysis reports
- **Tools**: File writing

## Design Patterns

### Routes/Orchestrator Pattern

The `UnitTestManager` implements the orchestrator pattern by:
- Treating specialized agents as **tools** rather than direct collaborators
- Managing the overall workflow state and coordination
- Handling setup/teardown operations (Docker image lifecycle)
- Delegating specific tasks to specialized agents via tool calls

**Benefits:**
- Clear separation of concerns
- Centralized workflow control
- Easy to extend with new agent tools
- Simplified error handling and state management

### Evaluator-Optimized Pattern

The system uses evaluator agents to iteratively improve test quality:

1. **Code Review Evaluator**: Validates code quality before execution
2. **Test Execution Evaluator**: Validates runtime correctness

**Iterative Improvement Flow:**
```
Generate → Review → Fix → Re-review → Execute → Fix → Re-review → Execute → Success
```

**Benefits:**
- Ensures high-quality output through multiple validation passes
- Automatic error correction without manual intervention
- Configurable maximum attempts to prevent infinite loops
- Comprehensive feedback at each evaluation stage

## Project Structure

```
unit_test_agent/
├── src/
│   └── unit_test_agent/
│       ├── agents/
│       │   ├── models.py          # Pydantic models for structured I/O
│       │   ├── prompts.py         # System prompts for all agents
│       │   ├── tools.py           # Function tools for agents
│       │   ├── unit_test_manager.py  # Orchestrator agent
│       │   └── memory.py          # Attempt tracking state
│       ├── workflow.py            # Workflow orchestration
│       ├── cli.py                 # Command-line interface
│       ├── ui.py                  # Gradio web interface
│       ├── utils.py               # Utility functions
│       └── logger.py              # Logging configuration
├── examples/
│   └── my-project/                # Example project for experimentation
├── pyproject.toml                 # Package configuration
└── README.md                      # This file
```

## Configuration

### Environment Variables

The required environment variables depend on which LLM providers you choose to use. The naming pattern follows: `{PROVIDER_NAME}_MODEL`, `{PROVIDER_NAME}_API_KEY`, and `{PROVIDER_NAME}_BASE_URL` (where `PROVIDER_NAME` is the uppercase version of your provider name).

**Required Variables:**
- `UNIT_TEST_PROVIDER`: LLM provider name (e.g., "openai", "gemini")
- `{UNIT_TEST_PROVIDER}_MODEL`: Model identifier for the unit test provider
- `{UNIT_TEST_PROVIDER}_API_KEY`: API key for the unit test provider
- `{UNIT_TEST_PROVIDER}_BASE_URL`: Base URL (required for non-OpenAI providers, must support OpenAI-compatible responses endpoint)
- `CODE_REVIEW_PROVIDER`: LLM provider name for code review
- `{CODE_REVIEW_PROVIDER}_MODEL`: Model identifier for the code review provider
- `{CODE_REVIEW_PROVIDER}_API_KEY`: API key for the code review provider
- `{CODE_REVIEW_PROVIDER}_BASE_URL`: Base URL (required for non-OpenAI providers, must support OpenAI-compatible responses endpoint)

**Optional Variables:**
- `MAX_ALLOWED_CODE_REVIEW_ATTEMPTS`: Maximum code review iterations (default: 5)
- `MAX_ALLOWED_TEST_RUN_ATTEMPTS`: Maximum test run iterations (default: 3)

**Example Configuration:**

For OpenAI as both providers:
```bash
UNIT_TEST_PROVIDER=openai
OPENAI_MODEL=gpt-4
OPENAI_API_KEY=sk-...
# BASE_URL not required for OpenAI
CODE_REVIEW_PROVIDER=openai
OPENAI_MODEL=gpt-4
OPENAI_API_KEY=sk-...
```

For Gemini as code review provider:
```bash
CODE_REVIEW_PROVIDER=gemini
GEMINI_MODEL=gemini-pro
GEMINI_API_KEY=your-gemini-key
GEMINI_BASE_URL=https://generativelanguage.googleapis.com/v1beta
```

## Output

Generated test files are saved to the `tests/` directory in your project root. If the `tests/` directory does not exist, it will be created automatically. Each test file follows pytest conventions:

- File naming: `test_<original_filename>.py`
- Test class structure with comprehensive test methods
- Proper mocking using pytest-mock
- Type hints and docstrings
- 100% code coverage target

## Limitations & Future Improvements

### Current Limitations

- Simple in-memory state management for code review iteration and test run iteration attempt tracking (TODO: migrate to Memory MCP Server)

### Potential Enhancements

- Integration with Memory MCP Server for persistent state management
- Integration with CI/CD pipelines (use CLI interface instead of web UI for automation)

## License

MIT License - see LICENSE file for details

## Author

Dana Re

---

**Built with**: OpenAI Agents SDK, pytest, pytest-mock, Gradio, Docker
