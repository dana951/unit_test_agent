"""Main UI module for the Unit Test Agent."""

import asyncio
import json
from pathlib import Path
from typing import List

import gradio as gr

from ..agents.models import UnitTestAnalysisReport
from ..logger import get_logger
from ..utils import build_project_tree, pritty_print
from ..workflow import Workflow
from .javascript import get_file_selection_script
from .templates import ReportRenderer, TreeRenderer


class UnitTestUI:
    """Gradio-based UI for selecting Python files and generating unit tests."""
    
    def __init__(self, root_dir: str, output_dir: str):
        """
        Initialize the UI with project directories.
        
        Args:
            root_dir: Python project root directory to display
            output_dir: Output directory for generated tests
        """
        self.root_dir = root_dir
        self.output_dir = output_dir
        self.logger = get_logger(__name__)
        # Generate unique ID once and reuse it for consistency across refreshes
        self.unique_id = "ft_" + str(abs(hash(root_dir)))[:8]
    
    def _generate_tree_html(self, tree: dict | None, root_path: str) -> str:
        """
        Generate HTML for the interactive tree structure.
        
        Args:
            tree: Tree structure dictionary
            root_path: Root path of the project
            
        Returns:
            HTML string for the tree component
        """
        # Use consistent unique ID for this instance
        renderer = TreeRenderer(self.unique_id)
        return renderer.generate_tree_html(tree, root_path)
    
    def _refresh_tree(self) -> str:
        """
        Rebuild and return the updated tree HTML.

        Returns:
            Updated HTML string for the tree component
        """
        self.logger.info("🔄 Refreshing file tree...")
        tree = build_project_tree(self.root_dir)
        tree_html = self._generate_tree_html(tree, self.root_dir)
        self.logger.info("✅ File tree refreshed successfully")
        return tree_html
    
    def _process_selected_files(self, selected_files: str) -> tuple[List[str], List[str]]:
        """
        Parse and validate selected files from JSON input.
        Validates that selected paths still exist in the filesystem.
        
        Args:
            selected_files: JSON string of selected file paths

        Returns:
            Tuple of (valid_file_paths, missing_paths)
            - valid_file_paths: List of valid file paths to process
            - missing_paths: List of paths that no longer exist
        """
        self.logger.debug(f"Received input: {selected_files}")
        self.logger.debug(f"Root dir: {self.root_dir}")
        self.logger.debug(f"Output dir: {self.output_dir}")
        
        try:
            selected_paths = json.loads(selected_files) if selected_files else []
        except json.JSONDecodeError as e:
            self.logger.error(f"JSON decode failed: {e}")
            selected_paths = []
        
        self.logger.info("🤖 UNIT TEST AGENT - Selected Files and Folders:")
        
        if not selected_paths:
            self.logger.warning("No files or folders selected!")
            return [], []
        
        files = []
        folders = []
        missing_paths = []
        
        for path in selected_paths:
            path_obj = Path(path)

            # Check if path exists
            if not path_obj.exists():
                missing_paths.append(path)
                if path_obj.suffix == '.py':
                    self.logger.warning(f"  ⚠️  FILE NOT FOUND: {path}")
                else:
                    self.logger.warning(f"  ⚠️  FOLDER NOT FOUND: {path}")
                continue

            # Validate path is still a file or folder
            if path_obj.is_file():
                files.append(path)
                self.logger.info(f"  📄 FILE: {path}")
            elif path_obj.is_dir():
                folders.append(path)
                self.logger.info(f"  📁 FOLDER: {path}")
            else:
                # Path exists but is neither file nor directory (edge case)
                missing_paths.append(path)
                self.logger.warning(f"  ⚠️  PATH INVALID: {path} (exists but is not a file or directory)")
        
        # Log summary with missing paths information
        if missing_paths:
            self.logger.warning(f"⚠️  {len(missing_paths)} selected path(s) no longer exist and were skipped:")
            for missing in missing_paths:
                self.logger.warning(f"    - {missing}")
        
        self.logger.info(f"Total: {len(files)} files, {len(folders)} folders")
        if missing_paths:
            self.logger.info(f"Skipped: {len(missing_paths)} missing path(s)")
        self.logger.debug(f"files: {files}")
        self.logger.debug(f"folders: {folders}")
        
        return files, missing_paths
    
    # def _format_results_for_report(self, results: UnitTestAnalysisReport) -> List[dict]:
    #     """
    #     Format workflow results into a list of dictionaries for report rendering.
        
    #     Args:
    #         results: UnitTestAnalysisReport containing the results
            
    #     Returns:
    #         List of formatted result dictionaries
    #     """
    #     debug_results = results.unit_test_generation_results_debug_info.unit_test_generation_results
        
    #     formatted_results = []
    #     for result in debug_results:
    #         formatted_results.append({
    #             'python_file_path': result.python_file_path,
    #             'status': result.status,
    #             'unit_test_file_name': result.unit_test_file_name,
    #             'test_attempts': f"{result.num_test_run_attempts.num_test_run_attempts}/{result.num_test_run_attempts.max_allowed_test_run_attempts}",
    #             'review_attempts': f"{result.num_code_reviewer_attempts.num_code_review_attempts}/{result.num_code_reviewer_attempts.max_allowed_code_review_attempts}",
    #         })
        
    #     return formatted_results

    def _format_results_for_report(self, results: UnitTestAnalysisReport) -> List[dict]:
        """
        Format workflow results into a list of dictionaries for report rendering.
        
        Args:
            results: UnitTestAnalysisReport containing the results
            
        Returns:
            List of formatted result dictionaries
        """
        debug_results = results.unit_test_generation_results_debug_info.unit_test_generation_results
        
        formatted_results = []
        for result in debug_results:
            formatted_results.append({
                'python_file_path': result.python_file_path,
                'status': result.status,
                'unit_test_file_name': result.unit_test_file_name,
                'code_review_messages': f"Check if code review allowed message:{result.is_code_review_allowed_debug_info.message},\
                    final code review status message:{result.get_code_review_status_debug_info.message}",
                'test_run_messages': f"Check if test run allowed message:{result.is_test_run_allowed_debug_info.message},\
                    final test run status message:{result.get_test_run_status_debug_info.message}"
            })
        
        return formatted_results
    
    def _log_results_summary(self, results: UnitTestAnalysisReport) -> None:
        """
        Log summary statistics of workflow results.
        
        Args:
            results: UnitTestAnalysisReport containing the results
        """
        debug_results = results.unit_test_generation_results_debug_info.unit_test_generation_results
        
        pritty_print("🤖 UNIT TEST GENERATION RESULTS REPORT")
        self.logger.info(f"Total files processed: {len(debug_results)}")
        
        if not debug_results:
            self.logger.warning("No results to display in report.")
            return
        
        for idx, result in enumerate(debug_results):
            code_review_messages = f"Check if code review allowed message:{result.is_code_review_allowed_debug_info.message},\
                    final code review status message:{result.get_code_review_status_debug_info.message}"
            test_run_messages = f"Check if test run allowed message:{result.is_test_run_allowed_debug_info.message},\
                    final test run status message:{result.get_test_run_status_debug_info.message}"
            
            self.logger.info("-" * 80)
            self.logger.info(f"Result #{idx + 1}/{len(debug_results)}")
            self.logger.info(f"  📄 Python File Path: {result.python_file_path}")
            self.logger.info(f"  📝 Status: {result.status.upper()}")
            self.logger.info(f"  🧪 Unit Test File Name: {result.unit_test_file_name if result.unit_test_file_name else 'N/A'}")
            self.logger.info(f"  👁️  Code Review Messages: {code_review_messages}")
            self.logger.info(f"  🔄 Test Run Messages: {test_run_messages}")
            
        
        # Log summary statistics
        success_count = sum(1 for r in debug_results if r.status.lower() == 'success')
        blocked_count = sum(1 for r in debug_results if r.status.lower() == 'blocked')
        other_count = len(debug_results) - success_count - blocked_count
        
        self.logger.info("-" * 80)
        self.logger.info("📈 SUMMARY STATISTICS")
        self.logger.info(f"  ✅ Success: {success_count}")
        self.logger.info(f"  🚫 Blocked: {blocked_count}")
        if other_count > 0:
            self.logger.info(f"  ⚠️  Other: {other_count}")
        self.logger.info("=" * 80)
    
    def _workflow_report(self, results: UnitTestAnalysisReport) -> str:
        """
        Format workflow results into a tabular report.
        
        Args:
            results: UnitTestAnalysisReport containing the results
        
        Returns:
            Formatted HTML table string
        """
        # Log results summary
        self._log_results_summary(results)
        
        # Format results for rendering
        formatted_results = self._format_results_for_report(results)
        
        # Generate HTML report
        renderer = ReportRenderer()
        return renderer.generate_report_html(formatted_results)
    
    def workflow_start(self, selected_files: str) -> str:
        """
        Start the workflow for selected files.
        
        Args:
            selected_files: JSON string of selected file paths
        
        Returns:
            Formatted result string
        """
        # Parse and validate files list
        files, missing_paths = self._process_selected_files(selected_files)
        
        # Generate warning message if some paths are missing
        warning_msg = ReportRenderer.generate_missing_paths_warning(missing_paths)
        
        if not files:
            if missing_paths:
                return warning_msg + ReportRenderer.generate_no_valid_files_message()
            return "No files to process."
        
        # Run workflow for all selected files
        self.logger.info(f'Running workflow for {len(files)} file(s)')
        
        # Run async workflow
        try:
            with Workflow(root_path=self.root_dir, file_paths=files, output_dir=self.output_dir) as wf:
                if wf.is_ready:
                    results = asyncio.run(wf.run_workflow())
                    report_html = self._workflow_report(results)
                    return warning_msg + report_html if warning_msg else report_html
                return warning_msg + wf.message if warning_msg else wf.message
        except Exception as e:
            error_msg = f"❌ Error running workflow: {str(e)}, Exception type: {type(e).__name__}"
            self.logger.error(error_msg, exc_info=True)
            return warning_msg + error_msg if warning_msg else error_msg
    
    def create_interface(self) -> gr.Blocks:
        """
        Create and return the Gradio interface.
        
        Returns:
            Gradio Blocks interface
        """
        tree = build_project_tree(self.root_dir)
        tree_html = self._generate_tree_html(tree, self.root_dir)
        
        file_selection_script = get_file_selection_script()
        
        with gr.Blocks() as demo:
            # Tree HTML component (can be updated)
            tree_html_component = gr.HTML(value=tree_html)
            
            # Hidden refresh button (triggered by HTML button in tree)
            refresh_btn = gr.Button(
                "🔄 Refresh Tree",
                visible=True,
                elem_id=f"{self.unique_id}-refresh-btn"
            )
            
            # Dummy textbox to act as input (will be replaced by JS return value)
            dummy_input = gr.Textbox(value="", visible=False)
            
            # Generate Unit Tests button
            submit_btn = gr.Button(
                "🚀 Generate Unit Tests",
                variant="primary",
                size="lg"
            )
            
            # Output area to show results
            output_box = gr.HTML(
                label="Unit Test Generation Results",
                value="<div style='padding: 20px; color: #8b949e;'>Click 'Generate Unit Tests' to see results...</div>"
            )
            
            # Refresh button updates the tree HTML
            refresh_btn.click(
                fn=self._refresh_tree,
                inputs=[],
                outputs=[tree_html_component]
            )

            # Use dummy_input as input, JS will override its value
            submit_btn.click(
                fn=self.workflow_start,
                inputs=[dummy_input],
                outputs=[output_box],
                js=file_selection_script
            )
        
        return demo

