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
    """Response containing the test file name and the test file content."""
    test_file_name: str = Field(description="The test file name")
    test_file_content: str = Field(description="The test file content")


class FileSystemResult(BaseModel):
    """Response containing the test file name and the status of the file system operation."""
    test_file_name: str = Field(description="The test file name")
    status: str = Field(description="The status of the file system operation")