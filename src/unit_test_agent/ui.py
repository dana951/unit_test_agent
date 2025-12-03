import asyncio
import json
import gradio as gr
from pathlib import Path
from typing import List

from .workflow import Workflow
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
    
    def _has_python_files(self, path: Path) -> bool:
        """Check if a directory contains any .py files (recursively)."""
        if path.is_file():
            return path.suffix == '.py'
        
        try:
            for item in path.iterdir():
                if item.name.startswith('.') or item.name == '__pycache__':
                    continue
                if item.is_file() and item.suffix == '.py':
                    return True
                if item.is_dir() and self._has_python_files(item):
                    return True
        except PermissionError:
            pass
        return False
    
    def _build_tree_structure(self, root_path: str) -> dict | None:
        """Build a nested dictionary representing the file tree structure.
        Only includes .py files and folders containing .py files.
        """
        root = Path(root_path)
        
        def build_node(path: Path) -> dict | None:
            # Skip hidden files/folders and __pycache__
            if path.name.startswith('.') or path.name == '__pycache__':
                return None
                
            # For files, only include .py files
            if path.is_file():
                if path.suffix == '.py':
                    return {
                        "name": path.name,
                        "path": str(path),
                        "is_dir": False,
                        "children": []
                    }
                return None
            
            # For directories, only include if they contain .py files
            if path.is_dir():
                if not self._has_python_files(path):
                    return None
                    
                node = {
                    "name": path.name or str(path),
                    "path": str(path),
                    "is_dir": True,
                    "children": []
                }
                
                try:
                    children = sorted(path.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
                    for child in children:
                        child_node = build_node(child)
                        if child_node:
                            node["children"].append(child_node)
                except PermissionError as e:
                    logger.error(f"Permission error while building project structure for {path}: {e}")
                    
                
                return node
            
            return None
        
        return build_node(root)
    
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
    
    def _workflow_report(self, files: List[str], results: dict) -> str:
        """
        Format workflow results into a readable report.
        
        Args:
            files: List of file paths that were processed
            results: Dictionary mapping file paths to their results
        
        Returns:
            Formatted result string
        """
        # result = f"✅ Generated unit tests for {len(files)} file(s):\n\n"
        # for file_path, file_result in results.items():
        #     if file_result.get("status") == "success":
        #         import_path = file_result.get("import_path", "unknown")
        #         result += f"📄 {Path(file_path).name}\n"
        #         result += f"   Import path: {import_path}\n"
        #         result += f"   Status: ✅ Success\n\n"
        #     else:
        #         error = file_result.get("error", "Unknown error")
        #         result += f"📄 {Path(file_path).name}\n"
        #         result += f"   Status: ❌ Error: {error}\n\n"
        
        # return result
        return "Dana --> ToDo: Implement the workflow report"
    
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
            return self._workflow_report(files, results)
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
        tree = self._build_tree_structure(self.root_dir)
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
            
            # Output area to show selected files
            output_box = gr.Textbox(
                label="Selected Files",
                lines=10,
                interactive=False,
                placeholder="Click 'Generate Unit Tests' to see selected files..."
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
