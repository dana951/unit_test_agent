"""JavaScript code for the Unit Test Agent UI."""


def get_tree_toggle_script(unique_id: str, children_id: str) -> str:
    """
    Generate JavaScript for toggling tree node visibility.
    
    Args:
        unique_id: Unique identifier for the component instance
        children_id: ID of the children container element
        
    Returns:
        JavaScript code as a string
    """
    return f"(function(el){{var c=document.getElementById('{children_id}');if(c.classList.contains('hidden')){{c.classList.remove('hidden');el.textContent='▼';}}else{{c.classList.add('hidden');el.textContent='▶';}}}}(this))"


def get_checkbox_cascade_script(children_id: str) -> str:
    """
    Generate JavaScript for cascading checkbox selection to children.
    
    Args:
        children_id: ID of the children container element
        
    Returns:
        JavaScript code as a string
    """
    return f"(function(cb){{var container=document.getElementById('{children_id}');if(container){{container.querySelectorAll('.node-checkbox').forEach(function(child){{child.checked=cb.checked;}});}}}}(this))"


def get_expand_all_script(unique_id: str) -> str:
    """
    Generate JavaScript for expanding all tree nodes.
    
    Args:
        unique_id: Unique identifier for the component instance
        
    Returns:
        JavaScript code as a string
    """
    return f"(function(){{document.querySelectorAll('#{unique_id}-container .children-container').forEach(el=>el.classList.remove('hidden'));document.querySelectorAll('#{unique_id}-container .toggle-icon').forEach(el=>el.textContent='▼');}})()"


def get_collapse_all_script(unique_id: str) -> str:
    """
    Generate JavaScript for collapsing all tree nodes.
    
    Args:
        unique_id: Unique identifier for the component instance
        
    Returns:
        JavaScript code as a string
    """
    return f"(function(){{document.querySelectorAll('#{unique_id}-container .children-container').forEach(el=>el.classList.add('hidden'));document.querySelectorAll('#{unique_id}-container .toggle-icon').forEach(el=>el.textContent='▶');}})()"


def get_select_all_script(unique_id: str) -> str:
    """
    Generate JavaScript for selecting all checkboxes.
    
    Args:
        unique_id: Unique identifier for the component instance
        
    Returns:
        JavaScript code as a string
    """
    return f"(function(){{document.querySelectorAll('#{unique_id}-container .node-checkbox').forEach(cb=>cb.checked=true);}})()"


def get_deselect_all_script(unique_id: str) -> str:
    """
    Generate JavaScript for deselecting all checkboxes.
    
    Args:
        unique_id: Unique identifier for the component instance
        
    Returns:
        JavaScript code as a string
    """
    return f"(function(){{document.querySelectorAll('#{unique_id}-container .node-checkbox').forEach(cb=>cb.checked=false);}})()"


def get_file_selection_script() -> str:
    """
    Generate JavaScript for collecting selected file paths.
    
    Returns:
        JavaScript code as a string
    """
    return """
    (dummy) => {
        const checkboxes = document.querySelectorAll('.node-checkbox:checked');
        const paths = Array.from(checkboxes).map(cb => cb.getAttribute('data-path'));
        const jsonString = JSON.stringify(paths);
        console.log('Selected paths:', paths);
        console.log('JSON string:', jsonString);
        return jsonString;
    }
    """


def get_refresh_button_click_script(unique_id: str) -> str:
    """
    Generate JavaScript for clicking the hidden Gradio refresh button.
    
    Args:
        unique_id: Unique identifier for the component instance
        
    Returns:
        JavaScript code as a string
    """
    # Escape braces properly for f-string
    return (
        f"(function(){{"
        f"let btn=document.getElementById('{unique_id}-refresh-btn');"
        f"if(!btn){{"
        f"const allBtns=document.querySelectorAll('button');"
        f"for(let b of allBtns){{"
        f"if(b.getAttribute('data-testid')&&b.getAttribute('data-testid').includes('refresh')){{btn=b;break;}}"
        f"if(b.textContent&&b.textContent.trim().includes('Refresh Tree')){{btn=b;break;}}"
        f"}}"
        f"}}"
        f"if(btn){{btn.click();}}else{{console.error('Refresh button not found');}}"
        f"}})()"
    )

