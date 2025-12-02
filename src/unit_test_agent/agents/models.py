"""Pydantic models for AI agents."""

from typing import List
from pydantic import BaseModel, Field


class FileImport(BaseModel):
    """Represents a file and its correct import path."""
    file_path: str = Field(description="The absolute or relative path to the Python file")
    import_path: str = Field(description="The Python import path to use in test files")


class FileImportList(BaseModel):
    """Response containing import paths for multiple files."""
    file_imports: List[FileImport] = Field(description="List of file import mappings")

