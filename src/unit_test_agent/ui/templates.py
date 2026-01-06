"""HTML templates for the Unit Test Agent UI."""

import html
from typing import List

from .javascript import (
    get_checkbox_cascade_script,
    get_collapse_all_script,
    get_select_all_script,
    get_deselect_all_script,
    get_expand_all_script,
    get_refresh_button_click_script,
    get_tree_toggle_script,
)
from .styles import get_tree_styles


class TreeRenderer:
    """Renders the file tree structure as HTML."""
    
    def __init__(self, unique_id: str):
        """
        Initialize the tree renderer.
        
        Args:
            unique_id: Unique identifier for the component instance
        """
        self.unique_id = unique_id
        self.node_counter = 0
    
    def render_node(self, node: dict) -> str:
        """
        Render a single node in the tree structure as HTML.
        
        Args:
            node: Node dictionary with structure information
            
        Returns:
            HTML string for the node
        """
        node_id = f"{self.unique_id}_node_{self.node_counter}"
        self.node_counter += 1
        
        is_dir = node["is_dir"]
        name = node["name"]
        path = node["path"]
        children = node.get("children", [])
        
        result = '<div class="tree-node">'
        result += '<div class="node-row">'
        
        # Toggle icon for folders with children
        if is_dir and children:
            children_id = f"{node_id}_children"
            toggle_script = get_tree_toggle_script(self.unique_id, children_id)
            result += f'<span class="toggle-icon" onclick="{toggle_script}">▼</span>'
        else:
            result += '<span class="no-toggle"></span>'
        
        # Checkbox - for folders, add onclick to select/deselect children
        if is_dir and children:
            children_id = f"{node_id}_children"
            cascade_script = get_checkbox_cascade_script(children_id)
            result += f'''<input type="checkbox" class="node-checkbox" data-path="{html.escape(path)}" onclick="{cascade_script}">'''
        else:
            result += f'<input type="checkbox" class="node-checkbox" data-path="{html.escape(path)}">'
        
        # Icon and name
        if is_dir:
            result += '<span class="folder-icon">📁</span>'
            result += f'<span class="folder-label">{html.escape(name)}</span>'
        else:
            result += '<span class="file-icon">🐍</span>'
            result += f'<span class="file-label">{html.escape(name)}</span>'
        
        result += '</div>'
        
        # Children
        if is_dir and children:
            children_id = f"{node_id}_children"
            result += f'<div id="{children_id}" class="children-container">'
            for child in children:
                result += self.render_node(child)
            result += '</div>'
        
        result += '</div>'
        return result
    
    def generate_tree_html(self, tree: dict | None, root_path: str) -> str:
        """
        Generate complete HTML for the interactive tree structure.
        
        Args:
            tree: Tree structure dictionary
            root_path: Root path of the project
            
        Returns:
            Complete HTML string for the tree component
        """
        if tree is None:
            return "<div style='padding: 20px; color: #ff6b6b;'>No Python files found in this directory.</div>"
        
        styles = get_tree_styles(self.unique_id)
        expand_script = get_expand_all_script(self.unique_id)
        collapse_script = get_collapse_all_script(self.unique_id)
        select_script = get_select_all_script(self.unique_id)
        deselect_script = get_deselect_all_script(self.unique_id)
        refresh_script = get_refresh_button_click_script(self.unique_id)

        html_content = f"""
    {styles}
    
    <div id="{self.unique_id}-wrapper">
        <div class="main-header">
            <h1>🤖 Unit Test Agent</h1>
            <p>Select Python files to generate unit tests</p>
        </div>
        
        <div class="btn-row">
            <button onclick="{expand_script}">📂 Expand All</button>
            <button onclick="{collapse_script}">📁 Collapse All</button>
            <button onclick="{select_script}">☑️ Select All</button>
            <button onclick="{deselect_script}">⬜ Deselect All</button>
            <button onclick="{refresh_script}">🔄 Refresh Tree</button>
        </div>
        
        <div id="{self.unique_id}-container">
            <div class="root-info">
                <strong>📂 Root:</strong> {html.escape(root_path)}
            </div>
    """
        
        # Reset counter for this render
        self.node_counter = 0
        html_content += self.render_node(tree)
        
        html_content += """
        <div class="selection-box" id="selection-info">
            ✨ Check files to include in unit test generation
        </div>
    </div>
    </div>
    """
        
        return html_content


class ReportRenderer:
    """Renders the workflow results report and warning messages as HTML."""
    
    def __init__(self):
        """Initialize the report renderer."""
        pass

    def _get_status_class(self, status: str) -> tuple[str, str]:
        """
        Get CSS class and icon for a status.
        
        Args:
            status: Status string (success, aborted, etc.)
            
        Returns:
            Tuple of (CSS class, icon emoji)
        """
        status_lower = status.lower()
        if status_lower == 'success':
            return ("status-success", "✅")
        elif status_lower == 'aborted':
            return ("status-aborted", "❌")
        else:
            return ("status-other", "⚠️")
    
    def _format_file_path(self, file_path: str, max_length: int = 50) -> str:
        """
        Format and truncate file path for display.
        
        Args:
            file_path: Full file path
            max_length: Maximum display length
            
        Returns:
            Formatted file path string
        """
        escaped = html.escape(file_path)
        if len(escaped) > max_length:
            return "..." + escaped[-max_length+3:]
        return escaped
    
    def generate_report_html(self, results: List[dict], usage_info: dict = None) -> str:
        """
        Generate HTML report from workflow results.
        
        Args:
            results: List of result dictionaries from workflow
            usage_info: Dictionary containing token usage information
            
        Returns:
            HTML string for the report
        """
        from .styles import get_report_styles
        
        if not results:
            return "<div class='empty-message'>No results to display.</div>"
        
        styles = get_report_styles()
        
        # Generate token usage section
        usage_section = ""
        if usage_info:
            total_tokens = usage_info.get('total_tokens', 0)
            input_tokens = usage_info.get('input_tokens', 0)
            output_tokens = usage_info.get('output_tokens', 0)
            requests = usage_info.get('requests', 0)
            cached_tokens = usage_info.get('cached_tokens', 0)
            reasoning_tokens = usage_info.get('reasoning_tokens', 0)
            
            usage_section = f"""
            <div class="usage-container">
                <h3 class="usage-header">Token Usage Summary</h3>
                <div class="usage-stats">
                    <div class="usage-stat">
                        <span class="usage-label">Total Tokens</span>
                        <span class="usage-value">{total_tokens:,}</span>
                    </div>
                    <div class="usage-stat">
                        <span class="usage-label">Input Tokens</span>
                        <span class="usage-value">{input_tokens:,}</span>
                    </div>
                    <div class="usage-stat">
                        <span class="usage-label">Output Tokens</span>
                        <span class="usage-value">{output_tokens:,}</span>
                    </div>
                    <div class="usage-stat">
                        <span class="usage-label">API Requests</span>
                        <span class="usage-value">{requests:,}</span>
                    </div>
                    {f'<div class="usage-stat"><span class="usage-label">Cached Tokens</span><span class="usage-value">{cached_tokens:,}</span></div>' if cached_tokens > 0 else ''}
                    <div class="usage-stat">
                        <span class="usage-label">Reasoning Tokens</span>
                        <span class="usage-value">{reasoning_tokens:,}</span>
                    </div>
                </div>
            </div>
            """

        html_content = f"""
        {styles}
        <div class="report-container">
            <h2 class="report-header">🤖 Unit Test Generation Results</h2>
            {usage_section}
            <table class="report-table">
                <thead>
                    <tr>
                        <th class="header">Python File</th>
                        <th class="header">Status</th>
                        <th class="header">Test File</th>
                    </tr>
                </thead>
                <tbody>
        """
        
        for idx, result in enumerate(results):
            status_class, status_icon = self._get_status_class(result['status'])
            python_file = self._format_file_path(result['python_file_path'])
            test_file = self._format_file_path(result['unit_test_file_name'], max_length=40)
            status_display = html.escape(result['status'].upper())
            
            html_content += f"""
                    <tr>
                        <td class="file-path">{python_file}</td>
                        <td class="{status_class}">{status_icon} {status_display}</td>
                        <td class="test-file">{test_file}</td>
                    </tr>
            """
        
        html_content += """
                </tbody>
            </table>
        </div>
        """
        
        return html_content

    @staticmethod
    def generate_missing_paths_warning(missing_paths: List[str]) -> str:
        """
        Generate HTML warning message for missing paths.
        
        Args:
            missing_paths: List of paths that no longer exist
            
        Returns:
            HTML string for the warning message
        """
        if not missing_paths:
            return ""
        
        missing_list = "\n".join([f"  ⚠️ {html.escape(path)}" for path in missing_paths])
        
        return (
            f"<div style='padding: 15px; margin-bottom: 15px; background: #ffa657; "
            f"border-left: 4px solid #ff6b6b; border-radius: 6px; color: #0d1117;'>"
            f"<strong>⚠️ Warning:</strong> {len(missing_paths)} selected path(s) no longer exist and were skipped:<br>"
            f"<pre style='margin: 10px 0 0 0; font-size: 12px;'>{missing_list}</pre>"
            f"</div>"
        )
    
    @staticmethod
    def generate_no_valid_files_message() -> str:
        """
        Generate HTML message when no valid files are available to process.
        
        Returns:
            HTML string for the message
        """
        return "<div style='padding: 20px; color: #8b949e;'>No valid files to process. Please refresh the tree and select files again.</div>"

