# Unit Test AI Agent

An AI-powered workflow for automatically generating, reviewing, and validating unit tests for Python projects using the pytest framework.

## Overview

The **Unit Test AI Agent** is a multi-agent system that orchestrates the complete unit test generation lifecycle. It leverages specialized AI agents working in concert to produce unit tests using the pytest framework, with code coverage and mocking.

### Key Features

- 🤖 **Multi-Agent Architecture**: Specialized agents for import resolution, test generation, code review, test execution, and test result analysis
- 🔄 **Iterative Improvement**: Automatic fixing of failed tests through code review and test execution feedback loops
- 🐳 **Docker-Based Execution**: Isolated test execution environment ensuring security & reproducibility
- 🎯 **Code Coverage**: Generates tests targeting 100% code coverage
- 🧪 **Mocking**: Use of pytest-mock for dependency isolation
- 🖥️ **Interactive UI**: Gradio-based web interface for easy file selection and workflow execution
- ⚡ **Parallel Processing**: Unit tests for different Python files are generated in parallel for improved efficiency
- 📈 **Reporting**: Analysis reports showing Python file path, unit test generation status, and generated test file name for each Python file
- 💰 **Token Usage Tracking**: Token usage summary with detailed breakdown (total, input, output, cached, and reasoning tokens)

## Architecture

The system employs two key design patterns:

1. **Router/Orchestrator Pattern**: An Orchestrator `Unit Test Manager` Agent which orchestrates specialized agents as tools
2. **Evaluator-Optimizer Pattern**: Iterative evaluation and refinement between test generation, code review, and test execution

### System Architecture Diagram

```mermaid
graph LR
    %% Node Definitions
    User([Gradio UI])
    Python[Python Code]
    
    subgraph Env ["<h3 style='color:#FB8C00'><i>Infrastructure<i></h1>"]
        Docker1[<i>Setup<i></br> Docker Image Create]
        Docker3[<i>Teardown<i></br> Docker Image Remove]
    end

    subgraph Intelligence ["<h3 style='color:#0288D1'><i>AI Agent Layer<i></h1>"]
        Manager[<i>Agent<i></br> Orchestrator]
        ImportResolver[<i>Agent<i></br> Import Path Resolver]
        UnitTestGen[<i>Agent<i></br> Unit Test Generator]
        CodeReviewer[<i>Agent<i></br> Code Reviewer]
        TestRunner[<i>Agent<i></br> Test Runner]
        Analyzer[<i>Agent<i></br> Test Analyzer]
    end

    subgraph Tools ["<h3 style='color:#43A047'><i>Function Tools<i></h1>"]
        ReadFile[<i>function<i></br> Read python File]
        isCodeReviewAllowed[<i>function<i></br> Is Code Review Allowed]
        getCodeReviewStatus[<i>function<i></br> Get Code Review Status]
        isTestRunAllowed[<i>function<i></br> Is Test Run Allowed]
        Docker2[<i>function<i></br> Docker Run Unit Tests]
        getTestRunStatus[<i>function<i></br> Get Test Run Status]
        WriteFile[<i>function<i></br> Write Unit Test File]
    end

    %% Connections
    User --> Python
    
    Python -->|Infra SetUp| Docker1
    Python --->|Workflow Trigger| Manager
    Python -->|Infra Teardown| Docker3

    %% Orchestrator we
    Manager -->|Tool| ImportResolver
 
    Manager -->|Tool| UnitTestGen

    %% Generator Workflow
    UnitTestGen -->|Tool| CodeReviewer
    CodeReviewer -.->|Fix| UnitTestGen
    
    UnitTestGen -->|Tool| TestRunner
    TestRunner -.->|Fix| UnitTestGen
    
    %% Result Flow
    Manager -->|Handoff| Analyzer
    Analyzer -.->|Tests Report| Python
    
    %% Function calls
    Manager -->|Tool| ReadFile

    CodeReviewer --> |Tool| isCodeReviewAllowed
    CodeReviewer --> |Tool| getCodeReviewStatus
    
    TestRunner --> |Tool| isTestRunAllowed
    TestRunner --> |Tool| Docker2
    TestRunner --> |Tool| getTestRunStatus
    
    Analyzer --> |Tool| WriteFile

    %% Styling
    style User fill:#F3E5F5,stroke:#7B1FA2,stroke-width:2px
    style Python fill:#FFE0B2,stroke:#FB8C00,stroke-width:2px
    style Docker1 fill:#FFE0B2,stroke:#FB8C00,stroke-width:2px
    style Docker3 fill:#FFE0B2,stroke:#FB8C00,stroke-width:2px
    
    style Manager fill:#E1F5FE,stroke:#0288D1,stroke-width:2px
    style ImportResolver fill:#E1F5FE,stroke:#0288D1,stroke-width:2px
    style UnitTestGen fill:#E1F5FE,stroke:#0288D1,stroke-width:2px
    style CodeReviewer fill:#E1F5FE,stroke:#0288D1,stroke-width:2px
    style TestRunner fill:#E1F5FE,stroke:#0288D1,stroke-width:2px
    style Analyzer fill:#E1F5FE,stroke:#0288D1,stroke-width:2px

    style ReadFile fill:#E8F5E9,stroke:#43A047,stroke-width:2px
    style isCodeReviewAllowed fill:#E8F5E9,stroke:#43A047,stroke-width:2px
    style getCodeReviewStatus fill:#E8F5E9,stroke:#43A047,stroke-width:2px
    style isTestRunAllowed fill:#E8F5E9,stroke:#43A047,stroke-width:2px
    style Docker2 fill:#E8F5E9,stroke:#43A047,stroke-width:2px
    style getTestRunStatus fill:#E8F5E9,stroke:#43A047,stroke-width:2px
    style WriteFile fill:#E8F5E9,stroke:#43A047,stroke-width:2px
```

> **Note**: The diagram shows a single `Unit Test Generator` Agent for clarity. In practice, **multiple** `Unit Test Generator` Agents run in parallel (one per Python file), each with its own `Code Reviewer` and `Test Runner` tools.

> **Built with**: OpenAI Agents SDK, Gradio, Docker, Pydantic, uv, pytest, pytest-mock

> For workflow implementation details, see [Further Reading](#Further-Reading).

## Installation

### Prerequisites

- Python 3.12.0+
- Docker (for isolated test execution)
- `pyproject.toml` in your project root
- Modern Python project structure (src-layout with proper package structure). See [Python Packaging User Guide](https://packaging.python.org/en/latest/tutorials/packaging-projects/) for details
- OpenAI API key or compatible LLM provider (models with OpenAI compatible endpoints). See [Tested Providers](#tested-providers) section for tested models and providers

### Quick Start

The repository includes an **_example project_** under `examples/my-project/` that you can use to experiment with the agent

1. **Install the package**
   ```bash
   git clone <repository-url>
   cd unit_test_agent
   uv venv --python python3.12
   uv pip install .
   ```

2. **Configure the example project**
   
   Create a `.env` file in `./examples/my-project/` with your LLM provider credentials:
   ```bash
   UNIT_TEST_GENERATOR_PROVIDER=openai
   UNIT_TEST_GENERATOR_MODEL=gpt-5.1-codex-mini
   UNIT_TEST_GENERATOR_API_KEY=sk-your-api-key-here
   
   CODE_REVIEWER_PROVIDER=openai
   CODE_REVIEWER_MODEL=gpt-5-mini
   CODE_REVIEWER_API_KEY=sk-your-api-key-here

   SUPPORTING_AGENTS_PROVIDER=openai
   SUPPORTING_AGENTS_MODEL=gpt-4o-mini
   SUPPORTING_AGENTS_API_KEY=sk-your-openai-api-key-here
   ```
   
   > For detailed configuration options, including multi-provider setup and advanced settings, see [Configuration](#configuration).

3. **Activate the virtual environment**
   ```bash
   source .venv/bin/activate
   ```
4. **Run the agent (with the example project)**
   ```bash 
   testai ./examples/my-project -e ./examples/my-project/.env
   ```
   
   This opens a web interface at `http://127.0.0.1:7860` where you can select Python files and generate unit tests. See [Usage](#usage) section for detailed workflow steps.

## Usage

### Command Line Interface

Launch the interactive web UI:

```bash
testai [--env-file .env] [--verbose] /path/to/your/project_root 
```

**Options:**
- `--env-file, -e`: Path to environment file (optional)
- `--verbose, -v`: Enable debug logging
### Workflow Steps
1. **Launch the UI**: The command opens a web interface at `http://127.0.0.1:7860`
2. **Select Files**: Use the interactive file tree to select Python files for test generation. **Note**: Only `.py` files are displayed in the tree, and only folders containing `.py` files are shown.
3. **Generate Tests**: Click "🚀 Generate Unit Tests" to start the workflow
4. **Review Results**: View the analysis report showing for each file:
   - Python file path
   - Test generation status (`SUCCESS` or `ABORTED`)
   - Generated test file name (only for successful generations)
   - Token usage summary with detailed breakdown (total, input, output, cached, and reasoning tokens)

<img width="1222" height="876" alt="image" src="https://github.com/user-attachments/assets/df483596-6866-46f1-b4cb-a2f2006edbaa" />




## Output

Generated test files are saved to the `tests/` directory located directly under your project root. If the `tests/` directory does not exist, it will be created automatically. Each test file follows pytest conventions:

- File naming: `test_<original_filename>.py`
- Test class structure with test methods
- Mocking using pytest-mock
- Type hints and docstrings
- 100% code coverage target

> **Important Notes**:
> - **Overwrite Behavior**: If a test file already exists, it will be **overwritten** with the newly generated version. The workflow does not currently support updating or merging with existing test files.
> - **File Name Uniqueness**: The workflow does not currently support Python files with the same name in different directories. If multiple source files share the same name (e.g., `file1.py` in different paths), they would generate conflicting test file names in the `tests/` directory (e.g., `test_file1.py`), causing one to overwrite the other.



## Configuration

### Environment Variables

**REQUIRED Environment Variables:**

The workflow uses agent-specific environment variables that allow you to configure different models for different agent roles. This supports:

1. **Evaluator-Optimizer Pattern**: Different models for Unit Test Generator (generation) and Code Reviewer (evaluation/optimization)
2. **Cost Optimization**: Optional separate configuration for supporting agents that perform simpler tasks

**Unit Test Generator Configuration:**
- **`UNIT_TEST_GENERATOR_PROVIDER`**: Provider name (e.g., "openai"). If using a non-OpenAI provider, it must support OpenAI-compatible endpoints (required)
- **`UNIT_TEST_GENERATOR_MODEL`**: Model identifier (e.g., "gpt-5.1-codex-mini") (required)
- **`UNIT_TEST_GENERATOR_API_KEY`**: API key for the provider (required)
- **`UNIT_TEST_GENERATOR_BASE_URL`**: Base URL (required for non-OpenAI providers only, leave empty for OpenAI)

**Purpose**: Complex reasoning for generating high-quality unit tests.  
**Recommendation**: Use high-capability model with strong reasoning capabilities.

**Code Reviewer Configuration:**
- **`CODE_REVIEWER_PROVIDER`**: Provider name (e.g., "openai"). If using a non-OpenAI provider, it must support OpenAI-compatible endpoints (required)
- **`CODE_REVIEWER_MODEL`**: Model identifier (e.g., "gpt-5-mini") (required)
- **`CODE_REVIEWER_API_KEY`**: API key for the provider (required)
- **`CODE_REVIEWER_BASE_URL`**: Base URL (required for non-OpenAI providers only, leave empty for OpenAI)

**Purpose**: Evaluation and optimization of generated tests (Evaluator-Optimizer pattern).  
**Recommendation**: Use high-capability model with strong reasoning capabilities.

**Supporting Agents Configuration (OPTIONAL):**
- **`SUPPORTING_AGENTS_PROVIDER`**: Provider name (e.g., "openai"). If using a non-OpenAI provider, it must support OpenAI-compatible endpoints (optional)
- **`SUPPORTING_AGENTS_MODEL`**: Model identifier (e.g., "gpt-4o-mini") (optional)
- **`SUPPORTING_AGENTS_API_KEY`**: API key for the provider (optional)
- **`SUPPORTING_AGENTS_BASE_URL`**: Base URL (required for non-OpenAI providers only, leave empty for OpenAI) (optional)

**Used by**: Import Path Resolver, Test Runner, Test Analyzer, Unit Test Manager (Orchestrator)  
**Purpose**: Simple tasks that don't require complex reasoning.  
**Recommendation**: Use cost-efficient model with adequate capability.

> **Note**: `gpt-5` is **not supported** for Supporting Agents because the Unit Test Analyzer (handoff agent) uses this configuration, and the handoff mechanism does not support `gpt-5`. See [Handoff](#Handoff) section for details.

**Important**: If `SUPPORTING_AGENTS_PROVIDER` is not set, supporting agents will use the `Unit Test Generator` configuration (shared configuration). This provides a simple default setup while allowing cost optimization when needed.

**OPTIONAL Environment Variables:**

- `MAX_CONSECUTIVE_CODE_REVIEWS`: Maximum consecutive code review attempts allowed after each unit test code modification (default: 3) (Optional)
- `MAX_TEST_RUNS`: Maximum test run attempts allowed (default: 3) (Optional)
- `MAX_TURNS`: The maximum number of turns to run the agent for. A turn is defined as one AI invocation (including any tool calls that might occur) (default: 15) (Optional)
   
> **Note**: See the [Evaluator-Optimizer Pattern Details](#evaluator-optimizer-pattern-details) section for a detailed explanation of how these variables control the iterative refinement process.

### Why Use Different Models?

**Evaluator-Optimizer Pattern (Unit Test Generator vs Code Reviewer):**
- **Unit Test Generator**: Requires complex reasoning to understand code, design test cases, and generate comprehensive unit tests. Benefits from high-capability models with strong reasoning.
- **Code Reviewer**: Evaluates and optimizes generated tests. Using a different model (or even a different provider) provides independent evaluation, reducing bias and improving test quality through diverse perspectives.

**Cost Optimization (Supporting Agents):**
- **Supporting Agents** (Import Path Resolver, Test Runner, Test Analyzer, Orchestrator) perform simpler tasks that don't require complex reasoning:
  - Import Path Resolver: Building project structure and mapping file paths to Python import paths
  - Test Runner: Executing tests and reporting results
  - Test Analyzer: Aggregating and formatting results
  - Orchestrator: Coordinating workflow
- Some of these agents are called frequently (especially Test Runner during iterative fixes), making cost-efficient models ideal for significant cost savings without quality degradation.

> **Note**: For reference of the environment variables and config examples refer to `.env.example` file located under the `unit_test_agent` root folder


## Further Reading

- [AI Framework](#AI-Framework)
- [Agent Roles & Responsibilities](#agent-roles--responsibilities)
- [Evaluator-Optimizer Pattern Details](#evaluator-optimizer-pattern-details)
- [Tool Call Order Management and Non-Deterministic LLM Handling](#tool-call-order-management-and-non-deterministic-llm-handling)
- [Infrastructure - Docker Image Lifecycle Management](#infrastructure---docker-image-lifecycle-management)
- [Project Structure](#project-structure)
- [Limitations & Future Improvements](#limitations--future-improvements)
- [Tested Providers](#tested-providers)
- [Known Issues](#known-issues)


## AI Framework

### OpenAI Agents SDK Framework

The system is built on the [OpenAI Agents SDK](https://github.com/openai/openai-agents-python), which provides the foundational capabilities for the multi-agent architecture:

- **Agent-as-Tool Pattern**: Specialized agents are converted to tools that can be invoked by the `Orchestrator` and the `Unit Test Generator` Agents, enabling hierarchical agent composition
- **Function Tools**: Function tools enable agents to interact with the system (file I/O, Docker operations, state management, etc.)
- **Model Settings**: Configuration capabilities that control LLM behavior, such as disabling parallel tool calls (`parallel_tool_calls=False`) to enforce _**serial**_ tool execution
- **Structured Output**: Pydantic models enforce type-safe agent responses, ensuring reliable data flow between agents
- **Handoff Mechanism**: Seamless transfer of control between agents with data filtering (selecting only relevant fields from the source agent's output) and transformation (reshaping the data structure to match what the target agent expects), 
                         enabling clean separation of concerns while maintaining data integrity. see [Handoff](#Handoff).
- **Tracing**: Observability and debugging for agent execution, tracking tool calls, agent interactions, and execution flow for monitoring and troubleshooting
- **Guardrails**: Input/output validation for agents and tools to ensure data quality, prevent invalid operations, and ensure security by preventing sensitive data from propagating. The SDK supports agent input/output guardrails and tool input/output guardrails.

This framework enables the multi-agent orchestration shown in the [System Architecture Diagram](#System-Architecture-Diagram), where agents can invoke other agents as tools, creating a flexible and composable system.

### Handoff 
- **data filtering and transformations**: 
In the OpenAI Agents SDK, handoff _data filtering_ and _transformations_ are mechanisms that control exactly what information is passed from one agent to the next when a task is **delegated**. 
By default, when an agent hands off a conversation to another specialized agent, the **entire conversation history** is provided to the new agent to maintain context. The filtering and transformations allow to customize this default behavior. 

- **In the Unit Test AI Agent Workflow**: 
The workflow removes the full conversation history, keeping only the Orchestrator’s final structured results (`UnitTestGenerationResults`).
These structured results are then repackaged into a single, clear user prompt that is sent to the Analyzer agent so it knows exactly what to analyze and where to write the outputs.

> **⚠️ Important**: According to OpenAI Agents SDK [GitHub repo filtering Example](https://github.com/openai/openai-agents-python/blob/main/examples/handoffs/message_filter.py), when using `gpt-5`, removing some of the items from the conversation history could break things, so this filtering is done only for other models.

## Agent Roles & Responsibilities

Understanding the [System Architecture Diagram](#System-Architecture-Diagram), each agent plays a specialized role in the workflow:

### Unit Test Manager (Orchestrator)
- **Role**: Central coordinator for the workflow
- **Responsibilities**:
  - Orchestrating Python import path resolution
  - Read the selected Python files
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
- **Tools**: 
  - Code reviewer
  - Test runner

### Unit Test Code Reviewer Agent
- **Role**: Evaluates test code quality
- **Responsibilities**:
  - Reviewing code for best practices
  - Validating mocking correctness
  - Ensuring 100% code coverage
  - Checking pytest feature usage
- **Evaluation Criteria**: Code quality, mocking, coverage, correctness, efficiency
- **Tools**:
  - `is_code_review_allowed` (state management and locking)
  - `get_code_review_status` (status reporting)

### Unit Test Runner Agent
- **Role**: Executes tests in isolated Docker environment
- **Responsibilities**:
  - Running pytest test suites
  - Capturing test results
  - Reporting failures with full tracebacks
- **Tools**:
  - `is_test_run_allowed` (state management and locking)
  - `run_unit_test` (Docker test execution)
  - `get_test_run_status` (status reporting)

### Unit Test Analyzer Agent (Handoff)
- **Role**: Final analysis and file persistence
- **Responsibilities**:
  - Analyzing all test generation results
  - Saving successful test files to output directory (only files with `status='success'`)
  - Generating analysis reports with Python file path, status, and test file name
- **Tools**: File writing
- **Guardrails**: Tool input guardrail is used to prevent unsuccessfully generated test files (files that did not pass code review and test run) from being written to the file system. This behavior was encountered when testing with `gpt-4o-mini`, where the Unit Test Analyzer Agent sometimes attempts to write files regardless of generation status (even after extensive prompt engineering effort).

## Evaluator-Optimizer Pattern Details

The system implements an **Evaluator-Optimizer Pattern** where the `Unit Test Generator` agent iteratively refines tests through Code Review and Test Execution evaluation loops:

1. **Code Review Evaluator**: Validates code quality, mocking correctness, coverage, pytest best practices
2. **Test Execution Evaluator**: Validates runtime correctness, dependency handling

**Iterative Improvement Flow**
```
Generate → Review → Fix → Re-review → Execute → Fix → Re-review → Execute → Success
```

#### Consecutive Code Review Attempts

The system employs a **consecutive code review attempt** strategy that resets after each unit test **_execution_** (test run). This design ensures that after each code change (initial generation or post-fix), the `Unit Test Generator` has a fresh opportunity to pass code review.

**Key Concepts:**
- **Consecutive Attempts**: A sequence of code review attempts that occurs after a single unit test code modification (initial generation or after fixing based on feedback)
- **Reset Mechanism**: When a test run is initiated (after code review approval), the consecutive code review counter resets, allowing a new cycle of consecutive attempts if the test run fails

**Environment Variables:**
- `MAX_CONSECUTIVE_CODE_REVIEWS`: Maximum **_consecutive_** code review attempts allowed after each unit test code modification (default: 3)
- `MAX_TEST_RUNS`: Maximum test run attempts allowed (default: 3)

> **Note**: These limits prevent potential endless loops and bound the LLM's iterative refinement process. When these limits are reached, the Unit Test Generator Agent is directed to abort the unit test generation process for that file, ensuring the workflow terminates gracefully rather than continuing indefinitely.


**Example Flow with `MAX_CONSECUTIVE_CODE_REVIEWS=2` and `MAX_TEST_RUNS=3`:**

**Scenario 1: Code Review Exhaustion**
1. Generate unit test code
2. Review (1/2) [NOT_APPROVED]
3. Fix code
4. Review (2/2) [NOT_APPROVED]
5. ABORTED

**Scenario 2: Full Iterative Cycle**
1. Generate unit test code
2. Review (1/2) [NOT_APPROVED]
3. Fix code
4. Review (2/2) [APPROVED]
5. Run (1/3) [FAILED]
6. Fix code
7. Review (1/2, reset) [NOT_APPROVED]
8. Fix code
9. Review (2/2) [APPROVED]
10. Run (2/3) [FAILED]
11. Fix code
12. Review (1/2, reset) [APPROVED]
13. Run (3/3) [FAILED]
14. ABORTED

## Tool Call Order Management and Non-Deterministic LLM Handling

A fundamental challenge in LLM systems and agentic workflows is the **non-deterministic nature of LLM tool calling behavior**. 
Despite well-crafted system prompts, LLMs may:
- Call tools in incorrect order
- Call tools more times than intended
- Attempt parallel tool calls when serial execution is required

This system implements a comprehensive defense-in-depth strategy to enforce correct tool call ordering and prevent race conditions, ensuring reliable workflow execution even when LLM behavior is unpredictable.

#### The Challenge

**Expected Tool Call Sequences:**
- **Unit Test Generator Agent** (LLM) → calls **Code Reviewer Agent** (tool) and **Test Runner Agent** (tool) ([Evaluator-Optimizer Pattern](#evaluator-optimizer-pattern-details))
- **Code Reviewer Agent** (LLM) → calls `is_code_review_allowed` (once) → [LLM performs review] → calls `get_code_review_status` (once)
- **Test Runner Agent** (LLM) → calls `is_test_run_allowed` (once) → calls `run_unit_test` (once) → calls `get_test_run_status` (once)


#### Solution Architecture

The system employs a **multi-layered approach** combining `state management`, `locking` mechanisms, `unique identifiers`, and `model configuration`:

#### 1. State Management Dictionaries

Two in-memory dictionaries track process state **per test file**:

- **`code_review_state_management`**: Tracks code review process state
  - `code_review_consecutive_attempts`: Current consecutive attempt count
  - `unique_code_review_id`: Unique identifier for the current review process
  - `is_locked`: Boolean indicating if a review process is in progress
  - `is_get_code_review_status_tool_called`: Flag to prevent duplicate tool calls
  - `code_review_progress_status`: Current status (IN_PROGRESS, APPROVED, NOT_APPROVED, ABORTED)

- **`test_run_state_management`**: Tracks test run process state
  - `test_runs_attempts`: Current test run attempt count
  - `unique_test_run_id`: Unique identifier for the current test run process
  - `is_locked`: Boolean indicating if a test run process is in progress
  - `is_run_unit_test_tool_called`: Flag to prevent duplicate tool calls
  - `is_get_test_run_status_tool_called`: Flag to prevent duplicate tool calls
  - `test_run_progress_status`: Current status (IN_PROGRESS, PASSED, FAILED, ABORTED)

#### 2. Locking Mechanism

**Purpose**: Prevent concurrent processes on the same test file resource.

**Implementation**:
- **Acquisition**: `is_code_review_allowed` and `is_test_run_allowed` acquire a lock on the test file resource before returning a unique ID
- **Release**: `get_code_review_status` and `get_test_run_status` release the lock just before returning the final status
- **Protection**: If a second agent attempts to start a process while a lock exists, the tool returns a graceful rejection message instead of allowing concurrent execution

**Benefits**:
- **Race Condition Prevention**: Ensures only one code review or test run process executes per test file at a time
- **Graceful Degradation**: Rejected agents receive clear feedback rather than causing system errors
- **State Consistency**: Prevents state corruption from overlapping processes

#### 3. Unique Identifier System

**Purpose**: Enforce tool call ordering and trace process execution.

**Implementation**:
- **Generation**: `is_code_review_allowed` generates `unique_code_review_id` (12-character hex string)
- **Propagation**: The unique ID is returned to the Code Reviewer Agent, which must use it as input to `get_code_review_status`
- **Validation**: `get_code_review_status` validates that the provided unique ID matches the state-managed ID

**Purpose**:

- **Order Enforcement**: By requiring the unique ID from `is_code_review_allowed` as input to `get_code_review_status`, the system creates a **data dependency** that encourages the LLM to call tools in the correct sequence. The LLM cannot call `get_code_review_status` without first obtaining the unique ID from `is_code_review_allowed`.

- **Process Tracing**: Each unique ID represents a single, atomic process (code review or test run). This enables precise tracking and logging of individual process lifecycles, making debugging and monitoring straightforward.

**Similar Pattern for Test Runs**: `is_test_run_allowed` generates `unique_test_run_id`, which must be provided to both `run_unit_test` and `get_test_run_status`.
Additionally, `run_unit_test` returns a `returncode` that the Test Runner agent must pass to `get_test_run_status`, further enforcing tool call order.

#### 4. Tool Call Deduplication

**Purpose**: Prevent LLMs from calling the same tool multiple times within a single process.

**Implementation**:
- Boolean flags in state management dictionaries track whether each tool has been called
- On tool invocation, the system checks if the flag is already set
- If a duplicate call is detected, the system returns an `ABORTED` status with a clear error message

**Example**: If `get_code_review_status` is called twice with the same `unique_code_review_id`, the second call is rejected.

#### 5. Model Configuration: Serial Tool Execution

**Purpose**: Disable parallel tool calls at the SDK level.

**Implementation**:
```python
from agents import Agent, ModelSettings

model_settings = ModelSettings(
    parallel_tool_calls=False  # Enforce serial tool execution
)

agent = Agent(
    name="My Agent",
    instructions="Your instructions here",
    model_settings=model_settings
    # ... other required attributes omitted for brevity
)
```

This configuration is applied to:
- Unit Test Generator Agent
- Unit Test Analyzer Agent
- Code Reviewer Agent  
- Test Runner Agent

**Benefits**:
- **Simplified Execution**: Since parallel tool calls are not required, enforcing serial execution eliminates the need to handle concurrent tool execution within a single agent, reducing complexity and preventing race conditions that could corrupt state

#### 6. Correlation Between Code Review and Test Run State

**State Reset on Test Run Initiation**: When `is_test_run_allowed` is called (indicating code review approval), the system:
- Resets `code_review_state_management` for that test file (removes the entry)
- Initializes `test_run_state_management` for that test file

**Rationale**: This ensures that if a test run fails, the Unit Test Generator can start a fresh cycle of consecutive code review attempts. The reset prevents stale state from previous code review cycles from interfering with new attempts.

#### Error Handling and Graceful Degradation

When incorrect tool call behavior is detected, the system:

1. **Logs Warning Messages**: Detailed logging helps diagnose LLM behavior issues
2. **Returns Aborted Status**: Tools return `ABORTED` status with descriptive messages
3. **Preserves State Integrity**: State management dictionaries are not corrupted by invalid calls
4. **Provides LLM Feedback**: Error messages are designed to be clear to the LLM, helping it understand what went wrong

#### Design Principles

This multi-layered approach recognizes that **LLM behavior is fundamentally non-deterministic**. Rather than relying solely on prompt engineering, the system implements **defensive programming patterns** at the tool level:

- **Fail-Safe Defaults**: Tools default to rejecting invalid operations
- **Explicit State Tracking**: All process state is explicitly managed in dictionaries
- **Idempotent Operations**: Tools can be safely called multiple times without side effects (after validation)

This architecture ensures that even if an LLM deviates from expected behavior, the system maintains correctness and provides actionable feedback rather than failing silently or corrupting state.


## Infrastructure - Docker Image Lifecycle Management

Docker image creation and teardown are handled by Python code (not by AI agents) since these operations are purely mechanical with no decision-making requirements. The workflow follows a three-stage process:

#### Stage 1: Base Image Creation
A base image is built from `Dockerfile.unit-test` containing:
- Base Python image (configurable, default: `python:3.12-alpine3.23`)
- `uv` package manager (via multi-stage build)
- Pre-installed pytest and pytest-mock in a virtual environment
- `entrypoint.sh` script for container initialization

#### Stage 2: Project-Specific Image Creation
1. A container is created from the `base image` with the Python project root bind-mounted to `/project_root` (the Python project for which unit tests will be generated)
2. The container's `entrypoint.sh` script installs the **project package** using `uv pip install /project_root`
3. The container is committed to create the final `unit test image`
4. The temporary container and base image are cleaned up

#### Stage 3: Test Execution
The `unit test image` is used to execute generated tests in isolated containers, ensuring:
- Clean, reproducible environments - each unit test file execution starts fresh with no state pollution
- Network isolation (--network none) and non-root user to prevent malicious/untrusted LLM-generated code from compromising the host


### Docker Layer Caching Strategy

The Dockerfile is designed to leverage Docker's layer caching mechanism:

- **Base layers** (Python base image, uv binary, pytest/pytest-mock installation) are cached and reused across workflow runs
- **Project-specific layer** (project package installation) is created fresh for each workflow execution
- This design enables fast `unit test image` creation when pytest/uv versions remain unchanged, allowing efficient re-execution of test generation workflows

> **CI/CD Best Practice**: In CI/CD environments, consider pre-building the unit test **base** image in a separate pipeline/process and pushing it to a Docker registry. The workflow can then pull the pre-built `base image` by tag instead of building it on-the-fly. This approach:
- Reduces workflow execution time
- Allows versioning of test environments (e.g., `unit-test-base:v1.0.0`)

### Package Management with `uv`

The system uses [`uv`](https://github.com/astral-sh/uv) for Python package management instead of traditional `pip`:

- **Performance**: `uv` is significantly faster than `pip` for package installation
- **Virtual Environment Management**: `uv` creates and automatically manages virtual environments
- **Multi-stage Docker Build**: The `uv` binary is copied from a distroless image in a multi-stage build, avoiding dependency on system package managers for uv installation (pip, apk, etc.) that may vary across base images

## Project Structure

```
unit_test_agent/
├── src/
│   └── unit_test_agent/
│       ├── agents/
│       │   ├── models.py          # Pydantic models for Structured Agent Output
│       │   ├── prompts.py         # System prompts for all agents
│       │   ├── tools.py           # Function tools for agents
│       │   ├── unit_test_manager.py  # Orchestrator agent implementation
│       │   ├── memory.py          # In-memory state tracking (Code Review & Test Run attempts)
│       │   └── tokenizer.py       # Token usage tracking and reporting
│       ├── services/
│       │   └── docker_client.py   # Docker SDK wrapper for image/container operations
│       ├── ui/
│       │   ├── ui.py              # Gradio web interface
│       │   ├── templates.py       # UI templates
│       │   ├── styles.py          # UI styling
│       │   └── javascript.py      # UI JavaScript logic
│       ├── workflow.py            # Workflow orchestration (Docker lifecycle, agent execution)
│       ├── cli.py                 # Command-line interface
│       ├── utils.py               # Utility functions
│       ├── logger.py              # Logging configuration
│       └── Dockerfile.unit-test   # Multi-stage Dockerfile for test execution environment
├── examples/
│   └── my-project/                # Example project for experimentation
├── pyproject.toml                 # Package configuration
└── README.md                      # This file
```

## Limitations & Future Improvements

### Current Limitations

1. **Import Path Resolution**: The Import Path Resolver is a single point of failure. If it generates incorrect import paths, all generated tests will fail. No validation mechanism currently exists to catch these errors early.

2. **Base Image & Pytest Version Configuration**: The base Python image and Pytest and pytest-mock versions are hardcoded. No mechanism exists yet to:
   - Specify versions via CLI and/or Environment variables
   - Read versions from `pyproject.toml` under `[dev]` or a dedicated `[unit-test-agent]` section
   - Propagate version information to `Unit Test Generator` and `Code Reviewer` agents system prompts

3. **Local Docker Only**: The system requires `Docker client` and `Docker engine` on the same host (bind mount python root project to the "base container" for project installation in a virtual environment). Remote Docker hosts are currently not supported.

4. **Test File Overwrite Behavior**: The workflow currently supports generating new unit test files from scratch only. It does not support updating existing unit test files. If a unit test file (e.g., `test_foo.py`) already exists in the `tests/` directory, running the workflow on the corresponding source file (`foo.py`) will **overwrite** the existing test file with a newly generated one, rather than updating or merging with the existing tests.

5. **Duplicate File Name Handling**: The system does not support multiple Python files with the same name in different directories. Since generated test files are placed directly in the `tests/` folder (e.g., `tests/test_file1.py`), if two source files named `file1.py` exist in different paths, both would generate `test_file1.py` in the same location, causing one to overwrite the other.

6. **`gpt-5` Model Limitation**: `gpt-5` is not supported for agents involved in the handoff mechanism:
   - **Supporting Agents** (if `SUPPORTING_AGENTS_PROVIDER` is set) - because Unit Test Analyzer uses this configuration
   - **Unit Test Generator** (if `SUPPORTING_AGENTS_PROVIDER` is not set) - because Unit Test Analyzer falls back to this configuration
   
   This limitation exists because the handoff mechanism (Unit Test Manager → Unit Test Analyzer) uses conversation history filtering that is incompatible with `gpt-5`. For more details, refer to the [Handoff](#Handoff) section.
   
   **Note**: `gpt-5` can still be used for **Code Reviewer** configuration, as it is not involved in the handoff mechanism.

### Future Improvements

1. **Import Path Validation**: Add validation mechanisms to verify import paths before test generation, catching errors early in the workflow (fail fast).

2. **Base Image & Pytest Version Management**: 
   - Support reading pytest/pytest-mock versions from `pyproject.toml`
   - Add CLI flags to override versions and/or Environment variables
   - Propagate version information to unit test generator agent system prompts to ensure generated tests use the correct versions

3. **Remote Docker Support**: Support remote Docker hosts by:
   - **Base image** : Static, not project-specific. Can be pre-built and pushed to a registry
   - **Final unit test image**: Build using a new Dockerfile that:
     - Uses `FROM <base-image>`
     - `COPY` the Python project root (sent as build context)
     - Runs `uv pip install /project_root` to install the project package
     - Builds the final image directly (no container commit)
   - **Difference**:
     - **Local**: Base image → create container with bind mount → install project package → commit container to image
     - **Remote**: Base image → build new image with Dockerfile (COPY project + install project package) → final image
   - **Note**: The base image remains static; only the final image build changes from commit-based to Dockerfile-based
   - Configure Docker client to connect to remote Docker daemon

5. **CI/CD Integration**: Enhance CLI interface for automation-friendly usage in CI/CD pipelines (non-interactive mode; no web interface).


## Tested Providers

This section documents the LLM providers and models that have been tested with this system.

### OpenAI

- **Status**: ✅ Tested and verified
- **Tested Models**:
  - **Unit Test Generator**: `gpt-5.1-codex-mini`
  - **Code Reviewer**: `gpt-5-mini`
  - **Supporting Agents** (Import Path Resolver, Test Runner, Test Analyzer, Orchestrator): `gpt-4o-mini`

### Other Providers with OpenAI Compatible Endpoints

- **Status**: ⏳ Not Tested
- **Note**: If you want to try other LLM providers, they must support OpenAI compatible endpoints. These have not been tested and may not work with the workflow.

### Google/Gemini

- **Status**: ❌ Not Supported
- **Reason**: Gemini models have fundamental incompatibilities with the workflow's structured outputs and tool calling requirements. See [Known Issues - Gemini Model Incompatibility](#gemini-model-incompatibility) for details.


## Known Issues

#### Gemini Model Incompatibility

**Issue**: Various Gemini model families exhibit incompatibilities that prevent their use in the workflow. The workflow requires reliable structured outputs and tool calling capabilities for agents that use function tools with structured output validation.

- **Root Cause**: 
  - **Gemini 2.5 family**: Does not support structured outputs (JSON mode) in combination with tool calling within the same conversation context. When function calling is combined with structured outputs, models reject structured output requests with `INVALID_ARGUMENT: Function calling with a response mime type: 'application/json' is unsupported`
  - **Gemini 2.0 Flash**: Exhibits non-deterministic tool calling behavior with infinite loops of tool invocations
  - **Gemini 3 Flash Preview**: Encounters 400 bad request errors
- **Affected Models**: Gemini 2.5 family, Gemini 2.0 Flash, Gemini 3 Flash Preview
- **Impact**: Cannot use Gemini models for any agent role in the workflow
- **References**: 
  - [OpenAI Agents SDK Issue #236](https://github.com/openai/openai-agents-python/issues/236)
  - [Google Genai SDK Issue #706](https://github.com/googleapis/python-genai/issues/706)

#### Docker SDK Heredocs Support

**Issue**: Docker SDK version 7.1.0 has a known issue with heredocs in Dockerfiles.

- **Reference**: [Heredocs not working in Dockerfiles](https://github.com/docker/docker-py/issues/3246)
- **Impact**: Heredocs syntax (`<<EOF ... EOF`) in Dockerfiles is not properly supported
- **Workaround**: The Dockerfile uses `echo` commands to create the `entrypoint.sh` script instead of heredocs


## License

MIT License - see LICENSE file for details

## Author

Dana Re
