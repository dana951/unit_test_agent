"""Pydantic models for AI agents."""

from typing import List
from pydantic import BaseModel, Field


class FileImport(BaseModel):
    """Represents a file and its correct import path."""
    file_path: str = Field(description="The absolute path to the Python file")
    import_path: str = Field(description="The Python import path to use in test files")


class FileImportList(BaseModel):
    """Response containing import paths for multiple files."""
    file_imports: List[FileImport] = Field(description="List of file import mappings")


class FileSystemResult(BaseModel):
    """Response containing the test file name and the status of the file system operation."""
    test_file_name: str = Field(description="The test file name")
    status: str = Field(description="The status of the file system operation")


class DockerContainerResult(BaseModel):
    """Response containing the message, status, container id, and container name of the docker container operation."""
    message: str = Field(description="The message of the docker container operation")
    status: str = Field(description="The status of the docker container operation")
    container_id: str = Field(description="The container id of the docker container")
    container_name: str = Field(description="The name of the docker container")


class FailedTest(BaseModel):
    """Response containing the name and the failure details of the failed test."""
    test_name: str = Field(description="The name of the test that failed")
    failure_details: str = Field(description="The COMPREHENSIVE and DETAILED failure details of the test that failed")


class FailedUnitTestReport(BaseModel):
    """Response containing the unit test file name and the status of the unit test runner operation."""
    short_test_summary_info: str = Field(description="This is a short test summary info (for example: 3 failed, 2 passed, 1 skipped, 0 xfailed, 0 xpassed, 1 error).")
    failed_tests_total_number: int = Field(description="The total number of the FAILED tests.")
    failed_tests: List[FailedTest] = Field(description="This is a list failed tests")


class UnitTestRunnerDebugInfo(BaseModel):
    """Response containing the debug information of the unit test run operation."""
    message: str = Field(description="The message of the unit test run operation")
    returncode: int = Field(description="The return code of the unit test run operation")
    command: list[str] = Field(description="The command used to run the unit test file")
    stdout: str = Field(description="The standard output of the unit test run operation")
    stderr: str = Field(description="The standard error of the unit test run operation")


class CodeReviewTestFunctionDetails(BaseModel):
    """Response containing the code review details of the test function of the unit test file."""
    test_function_name: str = Field(description="The name of the test function")
    test_function_code_review_issue: str = Field(description="The DETAILED description of the code review issue of the test function")
    

class CodeReviewIssue(BaseModel):
    """Response containing a code review issue of the unit test file."""
    issue_description: str = Field(description="The DETAILED description of the code review issue")
    test_function_details: CodeReviewTestFunctionDetails = Field(description="The details of the test function that has the code review issue,\
    'N/A' if the issue DOES NOT related to a specific test function")
    issue_fix_recommendation: str = Field(description="The DETAILED fix recommendation for the code review issue")


class UnitTestCodeReviewerAttempts(BaseModel):
    """Response containing the attempts of the unit test code review operation."""
    is_code_review_max_attempts_reached: bool = Field(description="Whether the maximum number of code review attempts has been reached")
    num_code_review_attempts: int = Field(description="The number of code review attempts")
    max_allowed_code_review_attempts: int = Field(description="The maximum number of code review attempts allowed")
    message: str = Field(description="The message of is_code_review_max_attempts_reached check")


class UnitTestCodeReviewerReport(BaseModel):
    """Response containing the code review results of the unit test file."""
    status: str = Field(description="The status of the unit test code review operation. \
    Possible values are: 'success' (if no code review issues were found), 'error' (if code review issues were found),\
         'BLOCKED' (if the maximum number of code review attempts has been reached)")
    code_review_results: list[CodeReviewIssue] = Field(description="The code review results of the unit test file, 'N/A' if the status is 'BLOCKED'")
    num_code_reviewer_attempts_debug_info: UnitTestCodeReviewerAttempts = Field(description="The debug information of the number of code review attempts")


class UnitTestRunnerAttempts(BaseModel):
    """Response containing the detailed report of the unit test run operation."""
    is_test_run_max_attempts_reached: bool = Field(description="Whether the maximum number of test runs attempts has been reached")
    num_test_run_attempts: int = Field(description="The number of test run attempts")
    max_allowed_test_run_attempts: int = Field(description="The maximum number of test runs allowed")
    message: str = Field(description="The message of the is_test_run_max_attempts_reached check")


class UnitTestRunnerReport(BaseModel):
    """Response containing the detailed report of the unit test run operation."""
    unit_test_file_name: str = Field(description="The unit test file name")
    status: str = Field(description="The status of the unit test run operation. Possible values are:\
         'success' (if no failed tests were found), 'error' (if failed tests were found),\
             'BLOCKED' (if the maximum number of test runs attempts has been reached)")
    failed_tests_report: FailedUnitTestReport = Field(description="The report of the unit test runner operation, 'N/A' if the status is 'BLOCKED'")
    is_unexpected_error: bool = Field(description="Whether the unit test run operation encountered an unexpected error, 'N/A' if the status is 'BLOCKED'")
    unit_test_run_debug_info: UnitTestRunnerDebugInfo = Field(description="The debug information of the unit test run operation, 'N/A' if the status is 'BLOCKED'")
    num_test_run_attempts_debug_info: UnitTestRunnerAttempts = Field(description="The debug information of the test run attempts")


class UnitTestResult(BaseModel):
    """Response containing the unit test file name and the unit test file content 
       and the Python file path that the unit tests are generated for."""
    status: str = Field(description="The status of the unit test run operation.\
        Possible values are: 'success' (if code review pass AND if no failed tests were found in the unit test run operation),\
            BLOCKED' (if the maximum number of code review attempts has been reached OR if the maximum number of test runs attempts has been reached)")
    unit_test_file_name: str = Field(description="The unit test file name")
    unit_test_file_content: str = Field(description="The unit test file content OR 'N/A' if the 'status' is 'BLOCKED'")
    python_file_path: str = Field(description="The Python file path that the unit tests are generated for")
    num_test_run_attempts: UnitTestRunnerAttempts = Field(description="The information of the test run attempts")
    num_code_reviewer_attempts: UnitTestCodeReviewerAttempts = Field(description="The information of the number of code review attempts")


class UnitTestGenerationResults(BaseModel):
    """Response containing the unit test generation results for all the python files."""
    unit_test_generation_results: list[UnitTestResult] = Field(description="The list of the unit test generation results for ALL the python files")
    output_directory: str = Field(description="The output directory path where the unit test files will be created")


class UnitTestAnalyzerResult(BaseModel):
    """Response containing short summary of the unit test analysis result for a given python file."""
    python_file_path: str = Field(description="The Python file path that the unit tests are generated for")
    unit_test_file_name: str = Field(description="The unit test file name")
    status: str = Field(description="The status of the unit test analysis operation.\
        Possible values are: 'success' (if unit test file was generated successfully and saved to the output directory) OR\
                'BLOCKED' (if the maximum number of code review attempts has been reached OR\
                    if the maximum number of test runs attempts has been reached)")
    

class UnitTestAnalysisReport(BaseModel):
    """Response containing the unit test analysis report for all the python files."""
    unit_test_analysis_report: list[UnitTestAnalyzerResult] = Field(description="The analysis report of the All the unit test results for\
        ALL the python files")
    unit_test_generation_results_debug_info: UnitTestGenerationResults = Field(description="The debug information of the unit test\
        generation results for all the python files")