import asyncio
import html
import json
from pathlib import Path
from typing import List

import gradio as gr

from .agents.models import UnitTestAnalysisReport
from .workflow import Workflow
from .utils import build_project_tree
from .logger import get_logger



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
        self.workflow = Workflow()
    
    def _render_node(self, node: dict, unique_id: str, node_counter: list[int]) -> str:
        """Render a single node in the tree structure as HTML."""
        node_id = f"{unique_id}_node_{node_counter[0]}"
        node_counter[0] += 1
        
        is_dir = node["is_dir"]
        name = node["name"]
        path = node["path"]
        children = node.get("children", [])
        
        result = '<div class="tree-node">'
        result += '<div class="node-row">'
        
        # Toggle icon for folders with children
        if is_dir and children:
            children_id = f"{node_id}_children"
            result += f'''<span class="toggle-icon" onclick="(function(el){{ var c = document.getElementById('{children_id}'); if(c.classList.contains('hidden')){{ c.classList.remove('hidden'); el.textContent='▼'; }} else {{ c.classList.add('hidden'); el.textContent='▶'; }} }})(this)">▼</span>'''
        else:
            result += '<span class="no-toggle"></span>'
        
        # Checkbox - for folders, add onclick to select/deselect children
        if is_dir and children:
            children_id = f"{node_id}_children"
            result += f'''<input type="checkbox" class="node-checkbox" data-path="{path}" onclick="(function(cb){{ var container = document.getElementById('{children_id}'); if(container){{ container.querySelectorAll('.node-checkbox').forEach(function(child){{ child.checked = cb.checked; }}); }} }})(this)">'''
        else:
            result += f'<input type="checkbox" class="node-checkbox" data-path="{path}">'
        
        # Icon and name
        if is_dir:
            result += '<span class="folder-icon">📁</span>'
            result += f'<span class="folder-label">{name}</span>'
        else:
            result += '<span class="file-icon">🐍</span>'
            result += f'<span class="file-label">{name}</span>'
        
        result += '</div>'
        
        # Children
        if is_dir and children:
            children_id = f"{node_id}_children"
            result += f'<div id="{children_id}" class="children-container">'
            for child in children:
                result += self._render_node(child, unique_id, node_counter)
            result += '</div>'
        
        result += '</div>'
        return result
    
    def _generate_tree_html(self, tree: dict | None, root_path: str) -> str:
        """Generate HTML for the interactive tree structure."""
        
        if tree is None:
            return "<div style='padding: 20px; color: #ff6b6b;'>No Python files found in this directory.</div>"
        
        # Use a unique ID prefix to avoid conflicts
        unique_id = "ft_" + str(abs(hash(root_path)))[:8]
        
        html = f"""
    <style>
        #{unique_id}-wrapper * {{
            box-sizing: border-box;
        }}
        
        #{unique_id}-wrapper {{
            background: #0d1117;
            padding: 25px;
            border-radius: 16px;
            font-family: 'SF Mono', 'Fira Code', 'Consolas', monospace;
        }}
        
        #{unique_id}-wrapper .main-header {{
            text-align: center;
            margin-bottom: 25px;
        }}
        
        #{unique_id}-wrapper .main-header h1 {{
            color: #58a6ff;
            font-size: 1.9rem;
            margin: 0 0 8px 0;
            font-weight: 700;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 12px;
        }}
        
        #{unique_id}-wrapper .main-header p {{
            color: #8b949e;
            font-size: 1rem;
            margin: 0;
        }}
        
        #{unique_id}-wrapper .btn-row {{
            display: flex;
            gap: 10px;
            margin-bottom: 20px;
            flex-wrap: wrap;
        }}
        
        #{unique_id}-wrapper .btn-row button {{
            background: #21262d;
            color: #c9d1d9;
            border: 1px solid #30363d;
            padding: 10px 16px;
            border-radius: 8px;
            cursor: pointer;
            font-size: 13px;
            font-family: inherit;
            font-weight: 500;
            transition: all 0.15s ease;
        }}
        
        #{unique_id}-wrapper .btn-row button:hover {{
            background: #30363d;
            border-color: #8b949e;
        }}
        
        #{unique_id}-container {{
            font-size: 14px;
            line-height: 1.8;
            background: #161b22;
            padding: 20px;
            border-radius: 12px;
            color: #e6edf3;
            max-height: 60vh;
            overflow-y: auto;
            border: 1px solid #30363d;
        }}
        
        #{unique_id}-container .tree-node {{
            margin-left: 0;
        }}
        
        #{unique_id}-container .tree-node .tree-node {{
            margin-left: 22px;
            padding-left: 14px;
            border-left: 2px solid #30363d;
        }}
        
        #{unique_id}-container .node-row {{
            display: flex;
            align-items: center;
            padding: 6px 10px;
            border-radius: 6px;
            margin: 3px 0;
            background: transparent;
        }}
        
        #{unique_id}-container .node-row:hover {{
            background: #21262d;
        }}
        
        #{unique_id}-container .toggle-icon {{
            width: 22px;
            height: 22px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            cursor: pointer;
            color: #f78166;
            font-size: 10px;
            flex-shrink: 0;
            border-radius: 4px;
            margin-right: 6px;
            user-select: none;
            font-weight: bold;
        }}
        
        #{unique_id}-container .toggle-icon:hover {{
            background: #30363d;
        }}
        
        #{unique_id}-container .no-toggle {{
            width: 22px;
            flex-shrink: 0;
            margin-right: 6px;
        }}
        
        #{unique_id}-container .node-checkbox {{
            width: 18px;
            height: 18px;
            margin-right: 12px;
            cursor: pointer;
            accent-color: #58a6ff;
            flex-shrink: 0;
        }}
        
        #{unique_id}-container .folder-icon {{
            margin-right: 10px;
            font-size: 18px;
        }}
        
        #{unique_id}-container .file-icon {{
            margin-right: 10px;
            font-size: 18px;
        }}
        
        #{unique_id}-container .folder-label {{
            color: #ffa657;
            font-weight: 600;
            font-size: 15px;
        }}
        
        #{unique_id}-container .file-label {{
            color: #79c0ff;
            font-size: 15px;
        }}
        
        #{unique_id}-container .children-container {{
            display: block;
        }}
        
        #{unique_id}-container .children-container.hidden {{
            display: none;
        }}
        
        #{unique_id}-container .root-info {{
            color: #7ee787;
            font-size: 13px;
            margin-bottom: 18px;
            padding: 12px 14px;
            background: #21262d;
            border-radius: 8px;
            border-left: 4px solid #7ee787;
            word-break: break-all;
        }}
        
        #{unique_id}-container .selection-box {{
            margin-top: 18px;
            padding: 12px 14px;
            background: #21262d;
            border-radius: 8px;
            border-left: 4px solid #58a6ff;
            font-size: 13px;
            color: #58a6ff;
        }}
    </style>
    
    <div id="{unique_id}-wrapper">
        <div class="main-header">
            <h1>🤖 Unit Test Agent</h1>
            <p>Select Python files to generate unit tests</p>
        </div>
        
        <div class="btn-row">
            <button onclick="(function(){{ document.querySelectorAll('#{unique_id}-container .children-container').forEach(el => el.classList.remove('hidden')); document.querySelectorAll('#{unique_id}-container .toggle-icon').forEach(el => el.textContent = '▼'); }})()">📂 Expand All</button>
            <button onclick="(function(){{ document.querySelectorAll('#{unique_id}-container .children-container').forEach(el => el.classList.add('hidden')); document.querySelectorAll('#{unique_id}-container .toggle-icon').forEach(el => el.textContent = '▶'); }})()">📁 Collapse All</button>
            <button onclick="(function(){{ document.querySelectorAll('#{unique_id}-container .node-checkbox').forEach(cb => cb.checked = true); }})()">☑️ Select All</button>
            <button onclick="(function(){{ document.querySelectorAll('#{unique_id}-container .node-checkbox').forEach(cb => cb.checked = false); }})()">⬜ Deselect All</button>
        </div>
        
        <div id="{unique_id}-container">
            <div class="root-info">
                <strong>📂 Root:</strong> {root_path}
            </div>
    """
        
        node_counter = [0]  # Use list to allow modification in nested function
        html += self._render_node(tree, unique_id, node_counter)
        
        html += """
        <div class="selection-box" id="selection-info">
            ✨ Check files to include in unit test generation
        </div>
    </div>
    </div>
    """
        
        return html
    
    def _process_selected_files(self, selected_files: str) -> List[str]:
        """
        Parse and validate selected files from JSON input.
        
        Args:
            selected_files: JSON string of selected file paths

        Returns:
            List of file paths to process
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
            return []
        
        files = []
        folders = []
        
        for path in selected_paths:
            if Path(path).is_file():
                files.append(path)
                self.logger.info(f"  📄 FILE: {path}")
            else:
                folders.append(path)
                self.logger.info(f"  📁 FOLDER: {path}")
        
        self.logger.info(f"Total: {len(files)} files, {len(folders)} folders")
        self.logger.debug(f"files: {files}")
        self.logger.debug(f"folders: {folders}")
        
        return files


    def _workflow_report(self, results: UnitTestAnalysisReport) -> str:
        """
        Format workflow results into a tabular report.
        
        Args:
            results: UnitTestAnalysisReport containing the results
        
        Returns:
            Formatted HTML table string
        """
        # Extract data from debug info results
        debug_results = results.unit_test_generation_results_debug_info.unit_test_generation_results
        
        # Log summary
        self.logger.info("=" * 80)
        self.logger.info("🤖 UNIT TEST GENERATION RESULTS REPORT")
        self.logger.info("=" * 80)
        self.logger.info(f"Total files processed: {len(debug_results)}")
        
        if not debug_results:
            self.logger.warning("No results to display in report.")
            return "<div style='padding: 20px; color: #8b949e;'>No results to display.</div>"
        
        # Build HTML table
        html_content = """
        <div style="padding: 20px; font-family: 'SF Mono', 'Fira Code', 'Consolas', monospace;">
            <h2 style="color: #58a6ff; margin-bottom: 20px; font-size: 1.5rem;">🤖 Unit Test Generation Results</h2>
            <table style="width: 100%; border-collapse: collapse; background: #161b22; border-radius: 8px; overflow: hidden; border: 1px solid #30363d;">
                <thead>
                    <tr style="background: #21262d;">
                        <th style="padding: 12px 16px; text-align: left; color: #58a6ff; font-weight: 600; border-bottom: 2px solid #30363d;">Python File</th>
                        <th style="padding: 12px 16px; text-align: left; color: #58a6ff; font-weight: 600; border-bottom: 2px solid #30363d;">Status</th>
                        <th style="padding: 12px 16px; text-align: left; color: #58a6ff; font-weight: 600; border-bottom: 2px solid #30363d;">Test File</th>
                        <th style="padding: 12px 16px; text-align: center; color: #58a6ff; font-weight: 600; border-bottom: 2px solid #30363d;">Test Run Attempts</th>
                        <th style="padding: 12px 16px; text-align: center; color: #58a6ff; font-weight: 600; border-bottom: 2px solid #30363d;">Code Review Attempts</th>
                    </tr>
                </thead>
                <tbody>
        """
        
        for idx, result in enumerate(debug_results):
            # Determine status color
            status_lower = result.status.lower()
            if status_lower == 'success':
                status_color = "#7ee787"
                status_icon = "✅"
            elif status_lower == 'blocked':
                status_color = "#f85149"
                status_icon = "🚫"
            else:
                status_color = "#ffa657"
                status_icon = "⚠️"
            
            # Format file paths (truncate if too long and escape HTML)
            python_file = html.escape(result.python_file_path)
            if len(python_file) > 50:
                python_file = "..." + python_file[-47:]
            
            test_file = html.escape(result.unit_test_file_name) if result.unit_test_file_name else "N/A"
            if len(test_file) > 40:
                test_file = "..." + test_file[-37:]
            
            # Escape status as well
            status_display = html.escape(result.status.upper())
            
            # Format attempts
            test_attempts = f"{result.num_test_run_attempts.num_test_run_attempts}/{result.num_test_run_attempts.max_allowed_test_run_attempts}"
            review_attempts = f"{result.num_code_reviewer_attempts.num_code_review_attempts}/{result.num_code_reviewer_attempts.max_allowed_code_review_attempts}"
            
            # Row background alternation
            row_bg = "#161b22" if idx % 2 == 0 else "#0d1117"
            
            html_content += f"""
                    <tr style="background: {row_bg}; border-bottom: 1px solid #30363d;">
                        <td style="padding: 12px 16px; color: #79c0ff; word-break: break-word; max-width: 300px;">{python_file}</td>
                        <td style="padding: 12px 16px; color: {status_color}; font-weight: 500;">{status_icon} {status_display}</td>
                        <td style="padding: 12px 16px; color: #c9d1d9; word-break: break-word; max-width: 250px;">{test_file}</td>
                        <td style="padding: 12px 16px; text-align: center; color: #c9d1d9;">{html.escape(test_attempts)}</td>
                        <td style="padding: 12px 16px; text-align: center; color: #c9d1d9;">{html.escape(review_attempts)}</td>
                    </tr>
            """
            
            # Log each result with detailed information
            self.logger.info("-" * 80)
            self.logger.info(f"Result #{idx + 1}/{len(debug_results)}")
            self.logger.info(f"  📄 Python File Path: {result.python_file_path}")
            self.logger.info(f"  📝 Status: {result.status.upper()}")
            self.logger.info(f"  🧪 Unit Test File Name: {result.unit_test_file_name if result.unit_test_file_name else 'N/A'}")
            self.logger.info(f"  🔄 Test Run Attempts: {test_attempts}")
            self.logger.info(f"  👁️  Code Review Attempts: {review_attempts}")
        
        html_content += """
                </tbody>
            </table>
        </div>
        """
        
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
        
        return html_content


    def workflow_start(self, selected_files: str) -> str:
        """
        Start the workflow for selected files.
        
        Args:
            selected_files: JSON string of selected file paths
        
        Returns:
            Formatted result string
        """
        # Parse and get files list
        files = self._process_selected_files(selected_files)
        
        if not files:
            return "No files to process."
        
        # Run workflow for all selected files
        self.logger.info(f'Running workflow for {len(files)} file(s)')
        
        # Run async workflow
        try:
            results = asyncio.run(self.workflow.run_workflow(
                file_paths=files,
                root_path=self.root_dir,
                output_dir=self.output_dir
            ))
            
            # Format and return results
            report_html = self._workflow_report(results)
            return report_html
        except Exception as e:
            error_msg = f"❌ Error running workflow: {str(e)}"
            self.logger.error(error_msg, exc_info=True)
            return error_msg
    
    def create_interface(self) -> gr.Blocks:
        """
        Create and return the Gradio interface.
        
        Returns:
            Gradio Blocks interface
        """
        tree = build_project_tree(self.root_dir)
        # tree = self._build_tree_structure(self.root_dir)
        tree_html = self._generate_tree_html(tree, self.root_dir)
        
        with gr.Blocks() as demo:
            gr.HTML(value=tree_html)
            
            # Dummy textbox to act as input (will be replaced by JS return value)
            dummy_input = gr.Textbox(value="", visible=False)
            
            # Button to get selected files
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
            
            # Use dummy_input as input, JS will override its value
            submit_btn.click(
                fn=self.workflow_start,
                inputs=[dummy_input],
                outputs=[output_box],
                js="""
                (dummy) => {
                    const checkboxes = document.querySelectorAll('.node-checkbox:checked');
                    const paths = Array.from(checkboxes).map(cb => cb.getAttribute('data-path'));
                    const jsonString = JSON.stringify(paths);
                    console.log('Selected paths:', paths);
                    console.log('JSON string:', jsonString);
                    return jsonString;
                }
                """
            )
        
        return demo
