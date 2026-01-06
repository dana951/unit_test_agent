"""CSS styles for the Unit Test Agent UI."""


def get_tree_styles(unique_id: str) -> str:
    """
    Generate CSS styles for the file tree component.
    
    Args:
        unique_id: Unique identifier for the component instance
        
    Returns:
        CSS styles as a string
    """
    return f"""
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
        
        #{unique_id}-refresh-btn {{
            display: none !important;
        }}
    </style>
    """


def get_report_styles() -> str:
    """
    Generate CSS styles for the results report.
    
    Returns:
        CSS styles as a string
    """
    return """
    <style>
        .report-container {
            padding: 20px;
            font-family: 'SF Mono', 'Fira Code', 'Consolas', monospace;
        }
        
        .report-header {
            color: #58a6ff;
            margin-bottom: 20px;
            font-size: 1.5rem;
        }
        
        .report-table {
            width: 100%;
            border-collapse: collapse;
            background: #161b22;
            border-radius: 8px;
            overflow: hidden;
            border: 1px solid #30363d;
        }
        
        .report-table thead tr {
            background: #21262d;
        }
        
        .report-table th {
            padding: 12px 16px;
            text-align: left;
            color: #58a6ff;
            font-weight: 600;
            border-bottom: 2px solid #30363d;
        }
        
        .report-table th.center {
            text-align: center;
        }

        .report-table th.header {
            text-align: left;
            color: #ffa657;
            font-weight: 600;
            border-bottom: 2px solid #30363d;
        }
        
        .report-table tbody tr {
            border-bottom: 1px solid #30363d;
        }
        
        .report-table tbody tr:nth-child(even) {
            background: #0d1117;
        }
        
        .report-table tbody tr:nth-child(odd) {
            background: #161b22;
        }
        
        .report-table td {
            padding: 12px 16px;
            color: #c9d1d9;
            word-break: break-word;
        }
        
        .report-table td.file-path {
            color: #79c0ff;
            max-width: 300px;
        }
        
        .report-table td.test-file {
            color: #79c0ff;
            max-width: 250px;
        }
        
        .report-table td.center {
            text-align: center;
        }
        
        .report-table td.status-success {
            color: #79c0ff;
            max-width: 250px;
        }
        
        .report-table td.status-aborted {
            color: #79c0ff;
            max-width: 250px;
        }
        
        .report-table td.status-other {
            color: #79c0ff;
            max-width: 250px;
        }
        
        .empty-message {
            padding: 20px;
            color: #8b949e;
        }
        
        .usage-container {
            background: #161b22 !important;
            border: 1px solid #30363d !important;
            border-radius: 8px !important;
            padding: 20px !important;
            margin-bottom: 25px !important;
            color: #e6edf3 !important;
        }

        .usage-container * {
            box-sizing: border-box !important;
        }

        .usage-header {
            color: #ffa657 !important;
            font-size: 1.2rem !important;
            margin: 0 0 15px 0 !important;
            font-weight: 600 !important;
            display: block !important;
        }
        
        .usage-header,
        h3.usage-header {
            color: #ffa657 !important;
        }
        
        .usage-stats {
            display: grid !important;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)) !important;
            gap: 15px !important;
        }
        
        .usage-stat {
            display: flex !important;
            flex-direction: column !important;
            padding: 12px !important;
            background: #0d1117 !important;
            border-radius: 6px !important;
            border: 1px solid #21262d !important;
        }

        .usage-label {
            color: #ffa657 !important;
            font-size: 0.85rem !important;
            margin-bottom: 6px !important;
            font-weight: 500 !important;
            display: block !important;
        }
        
        .usage-label,
        .usage-label span {
            color: #ffa657 !important;
        }

        .usage-value {
            color: #79c0ff !important;
            font-size: 1.3rem !important;
            font-weight: 700 !important;
            font-variant-numeric: tabular-nums !important;
            display: block !important;
        }
        
        .usage-value,
        .usage-value span {
            color: #79c0ff !important;
        }
    </style>
    """

