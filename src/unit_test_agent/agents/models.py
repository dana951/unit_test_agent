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


class UnitTestResult(BaseModel):
    """Response containing the test file name and the test file contenta 
       and the python file path that the unit tests are generated for."""
    test_file_name: str = Field(description="The test file name")
    test_file_content: str = Field(description="The test file content")
    python_file_path: str = Field(description="The Python file path that the unit tests are generated for")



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

class UnitTestRunnerReport(BaseModel):
    """Response containing the detailed report of the unit test run operation."""
    unit_test_file_path: str = Field(description="The unit test file path")
    status: str = Field(description="The status of the unit test run operation")
    failed_tests_report: FailedUnitTestReport = Field(description="The report of the unit test runner operation")
    is_unexpected_error: bool = Field(description="Whether the unit test run operation encountered an unexpected error")
    debug_info: UnitTestRunnerDebugInfo = Field(description="The debug information of the unit test run operation")

