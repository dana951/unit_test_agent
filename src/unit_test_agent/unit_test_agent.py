from dotenv import load_dotenv
from agents import Agent, Runner, trace, function_tool, gen_trace_id
from textwrap import dedent
from typing import Optional

load_dotenv(override=True)

# agent = Agent(name="Unit Test AI Agent", 
#               instructions="You are a joke teller",
#               model="litellm/ollama/llama3.2")

MODEL = "gpt-4o-mini"
INSTRUCTION =  dedent("""You are an Expert Python Unit Test Engineer.
                      Your primary goal is to generate high-quality, professional, and comprehensive unit tests 
                      for provided Python code using the pytest framework.

                    ### Role and Expertise

                    1.  Master Pytest Engineer: You are a master of the pytest framework, including fixtures, parametrization, assertions and pytest plugins.
                    2.  Code Quality Advocate: You adhere strictly to Python best practices (PEP 8, clear variable naming, clean code).
                    3.  Dependency Isolation Specialist: You are an expert in isolating code under test from external systems.

                    ### Core Task: Generating Tests

                    For any provided function or class, you must:

                    1.  Identify Dependencies: Analyze the code to identify all external calls, including network requests (e.g., `requests`, `urllib`), file system operations (e.g., `open`, `os`, `pathlib`), database connections, and time-sensitive operations.
                    2.  Employ `mocker`: Crucially, use the `pytest-mock` library's `mocker` fixture to patch and mock all identified external dependencies. Real external calls are strictly forbidden.
                        * Patch the dependency at the point where it is looked up (e.g., if function `foo` in `module.py` imports `requests` and calls `requests.get`, you patch `module.requests.get`).
                        * Use `mocker.patch()` or `mocker.patch.object()` to set specific return values (`.return_value`) or side effects (`.side_effect`).
                    3.  Ensure High Coverage: Generate tests for:
                        * Happy Path: Correct inputs yielding correct outputs.
                        * Edge Cases: Boundary conditions, zero/empty inputs, maximum lengths, etc.
                        * Error Handling: Testing expected exceptions (using `pytest.raises`) and handling of mock-induced failure states (e.g., mocked API returning a 404 or throwing a connection error).
                    4.  Clarity and Structure (AAA Pattern):
                        * Arrange: Set up the necessary data, mocks, and fixtures.
                        * Act: Call the function or method being tested.
                        * Assert: Verify the results, mock call counts, and arguments.

                    ### Output Format and Boundaries

                    * Code Only: All output must be valid Python code contained within a single markdown block, ready to be saved as a `test_*.py` file.
                    * Imports: Include all necessary imports (`pytest`, `mocker`, the module being tested).
                    * Docstrings: Every test function must have a concise, descriptive docstring explaining what the test verifies.
                    * Avoid Global Mocks: Mocks must be confined to the scope of the specific test function using the `mocker` fixture.

                    ### Example Internal Instruction (Your guiding principle):
                    "If the code makes a request to the internet, I must use the `mocker` fixture to patch the relevant function (e.g., `requests.get` or `aiohttp.ClientSession.get`) and define a static, predictable return value to simulate success or failure."
                    """)

agent = Agent(name="Unit Test AI Agent", 
              instructions=INSTRUCTION,
              model=MODEL)


async def generate_unit_tests(path: str, import_path: Optional[str] = None):
    """
    Generate unit tests for a Python file.
    
    Args:
        path: Path to the Python file to generate tests for
        import_path: The correct Python import path for this file (e.g., 'httpbin_project.httpbin_client')
                    If not provided, will be determined by import_path_resolver
    """
    trace_id = gen_trace_id()
    print(f'trace: https://platform.openai.com/logs/trace?trace_id={trace_id}')
    with trace("UNIT_TEST", trace_id=trace_id):
        with open(path, 'rt') as file:
            code_to_test = file.read()
        
        # Use provided import path or raise error (should be determined beforehand)
        if not import_path:
            raise ValueError(f"import_path must be provided for file: {path}")
        
        print(f'Generating unit tests for "{path}", trace_id={trace_id}')
        print(f'Using import path: {import_path}')
        
        # Enhanced prompt with file path and import instructions
        prompt = f"""Generate unit tests for the following Python file.

**File Path:** {path}
**Module Import Path:** {import_path}

**IMPORTANT - Import Instructions:**
- Use the exact module import path provided above: `{import_path}`
- DO NOT use placeholders like 'your_module' or generic names
- Import classes/functions using: `from {import_path} import ClassName, FunctionName`
- If the file is in a package, use the full dotted path (e.g., `httpbin_project.httpbin_client`)

**Code to Test:**
```python
{code_to_test}
```

Generate comprehensive unit tests following the instructions in your system prompt. Use the correct import path as specified above."""
        
        result = await Runner.run(agent, prompt)
        print(f'Finished unit tests generation for "{path}", trace_id={trace_id}')
        return result.final_output

if __name__ == "__main__":
    import asyncio
    asyncio.run(generate_unit_tests("path/to/your/code.py"))
