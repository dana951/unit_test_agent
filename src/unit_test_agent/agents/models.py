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
    output: str = Field(description="The output of the unit test run operation")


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


class UnitTestCodeReviewIsAllowedResponse(BaseModel):
    """Response containing the is code review allowed operation response."""
    # code_review_consecutive_attempts: int = Field(description="The code review consecutive attempts (including the current attempt) returned by the is code review allowed operation")
    # code_review_progress_status: str = Field(description="The progress status of the code review process returned by the is code review allowed operation (e.g. 'INITIALIZED', 'IN_PROGRESS', 'EXCEEDED_MAX_ALLOWED')")
    # is_code_review_allowed: bool = Field(description="Whether the code review is allowed returned by the is code review allowed operation (e.g. True, False)")
    message: str = Field(description="The message returned by the is code review allowed operation")


class UnitTestCodeReviewGetStatusResponse(BaseModel):
    """Response containing the get code review status operation response."""
    # status: str = Field(description="The status returned by the get code review status operation (e.g. 'APPROVED', 'NOT_APPROVED', 'ABORTED')")
    message: str = Field(description="The message returned by the get code review status operation")


class UnitTestCodeReviewerReport(BaseModel):
    """Response containing the code review results of the unit test file."""
    status: str = Field(description="The status of the unit test code review operation.\
         'ABORTED' if code review operation is NOT ALLOWED or the status returned by the get code review status operation\
             (e.g. 'APPROVED', 'NOT_APPROVED', 'ABORTED'")
    code_review_results: list[CodeReviewIssue] = Field(description="The code review results of the unit test file, 'N/A' if the status is 'ABBORTED'")
    is_code_review_allowed_debug_info: UnitTestCodeReviewIsAllowedResponse = Field(description="The debug information of the is code review allowed operation")
    get_code_review_status_debug_info: UnitTestCodeReviewGetStatusResponse = Field(description="The debug information of the get code review status operation")


class UnitTestRunnerGetStatusResponse(BaseModel):
    """Response containing the get test run status operation response."""
    # status: str = Field(description="The status returned by the get test run status operation (e.g. 'ABORTED', 'PASSED', 'FAILED')")
    message: str = Field(description="The message returned by the get test run status operation")


class UnitTestRunnerIsAllowedResponse(BaseModel):
    """Response containing the is test run allowed operation response."""
    # is_test_run_allowed: bool = Field(description="Whether the test run is allowed returned by the is test run allowed operation (e.g. True, False)")
    message: str = Field(description="The message returned by the is test run allowed operation")


class UnitTestRunnerReport(BaseModel):
    """Response containing the detailed report of the unit test run operation."""
    unit_test_file_name: str = Field(description="The unit test file name")
    status: str = Field(description="The status of the unit test run operation.\
         'ABORTED' if test run operation is NOT ALLOWED or the status returned by the get test run status operation\
             (e.g. 'PASSED', 'FAILED', 'ABORTED'")
    failed_tests_report: FailedUnitTestReport = Field(description="The report of the unit test runner operation, 'N/A' if the status is 'ABBORTED'")
    unit_test_run_debug_info: UnitTestRunnerDebugInfo = Field(description="The debug information of the unit test run operation, 'N/A' if the status is 'ABBORTED'")
    is_test_run_allowed_debug_info: UnitTestRunnerIsAllowedResponse = Field(description="The debug information of the is test run allowed operation")
    get_test_run_status_debug_info: UnitTestRunnerGetStatusResponse = Field(description="The debug information of the get test run status operation")


class UnitTestResult(BaseModel):
    """Response containing the unit test file name and the unit test file content 
       and the Python file path that the unit tests are generated for."""
    status: str = Field(description="The status of the unit test generation operation.\
        Possible values are: 'success' (if and ONLY if code review 'APPROVED' AND the unit test run operation 'PASSED'),\
            'ABBORTED' (if code review 'ABBORTED' or test run operation 'ABBORTED')")
    unit_test_file_name: str = Field(description="The unit test file name")
    unit_test_file_content: str = Field(description="The unit test file content OR 'N/A' if the 'status' is 'ABBORTED'")
    python_file_path: str = Field(description="The Python file path that the unit tests are generated for")
    is_test_run_allowed_debug_info: UnitTestRunnerIsAllowedResponse = Field(description="The debug information of the is test run allowed operation")
    get_test_run_status_debug_info: UnitTestRunnerGetStatusResponse = Field(description="The debug information of the get test run status operation")
    is_code_review_allowed_debug_info: UnitTestCodeReviewIsAllowedResponse = Field(description="The debug information of the is code review allowed operation")
    get_code_review_status_debug_info: UnitTestCodeReviewGetStatusResponse = Field(description="The debug information of the get code review status operation")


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
                'ABBORTED' (if the status of the unit test generation operation is 'ABBORTED')")
    

class UnitTestAnalysisReport(BaseModel):
    """Response containing the unit test analysis report for all the python files."""
    unit_test_analysis_report: list[UnitTestAnalyzerResult] = Field(description="The analysis report of All the unit test results for\
        ALL the python files")
    unit_test_generation_results_debug_info: UnitTestGenerationResults = Field(description="The debug information of the unit test\
        generation results for all the python files")