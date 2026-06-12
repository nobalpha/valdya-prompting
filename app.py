"""
Prompt Compiler - Streamlit UI
=========================================

A clean, 2-panel interface:
- Modal Dialog: Manage (Add/Edit) your partials.
- LEFT : Template Editor & Dynamic Variable List (Key-Value pairs).
- RIGHT: Rendered Output -> Instant live preview of the compiled prompt.
"""

import streamlit as st
from pathlib import Path

from compiler.engine import PromptCompiler

# Setup base directory and compiler
BASE_DIR = Path(__file__).resolve().parent
compiler = PromptCompiler(base_dir=BASE_DIR)

st.set_page_config(page_title="Prompt Workflow Builder", layout="wide")

# Initialize session state for dynamic variables if it doesn't exist
if "dynamic_vars" not in st.session_state:
    st.session_state.dynamic_vars = [
        {"key": "company_name", "value": "Valdya.net"},
        {"key": "target_date", "value": "2026-06-12"}
    ]

# ==================================================================== #
# MODAL POP-UP: Manage Partials
# ==================================================================== #


@st.dialog("⚙️ Manage Partials", width="large")
def manage_partials_modal():
    st.markdown("Create new partials or modify existing ones here.")
    tab_new, tab_edit = st.tabs(["➕ Add New", "✏️ Edit Existing"])

    with tab_new:
        with st.form("new_partial_form", clear_on_submit=True):
            new_name = st.text_input("File Name (e.g. rules.txt)")
            new_content = st.text_area("Content", height=150)
            submit_new = st.form_submit_button("Save New Partial")

            if submit_new:
                if new_name.strip() and new_content.strip():
                    fname = new_name.strip()
                    if not fname.endswith((".txt", ".md")):
                        fname += ".txt"
                    compiler.save_partial(fname, new_content)
                    st.success(f"Successfully saved {fname}!")
                    st.rerun()
                else:
                    st.error("Both File Name and Content are required.")

    with tab_edit:
        partials = compiler.list_partials()
        if not partials:
            st.info("No partials available to edit.")
        else:
            selected_partial = st.selectbox(
                "Select a partial to edit", partials)
            if selected_partial:
                current_content = compiler.get_partial_content(
                    selected_partial)
                with st.form("edit_partial_form"):
                    updated_content = st.text_area(
                        "Update Content", value=current_content, height=200)
                    submit_edit = st.form_submit_button("Update Partial")

                    if submit_edit:
                        compiler.save_partial(
                            selected_partial, updated_content)
                        compiler.env.cache.clear()
                        st.success(f"Successfully updated {selected_partial}!")
                        st.rerun()


# ==================================================================== #
# MAIN UI: Header
# ==================================================================== #
col_title, col_btn = st.columns([4, 1])
with col_title:
    st.title("🧩 Prompt Workflow Builder")
    st.caption("A simplified, two-panel workflow editor using Jinja2 partials.")
with col_btn:
    st.write("")
    if st.button("⚙️ Manage Partials", use_container_width=True):
        manage_partials_modal()

st.divider()

left_panel, right_panel = st.columns(2)

# ==================================================================== #
# LEFT PANEL: Template Editor & Manual Variables List
# ==================================================================== #
with left_panel:
    st.header("🛠️ Template Editor")

    partials = compiler.list_partials()
    if partials:
        st.info("**Available Partials:** " +
                ", ".join([f"`{p}`" for p in partials]))

    default_template = (
        "{% include 'partials/notion_db.txt' %}\n\n"
        "{% include 'partials/format_markdown.txt' %}\n\n"
        "TASK: Fetch records for {{ company_name }} on {{ target_date }}."
    )

    template_source = st.text_area(
        "Jinja2 Template",
        value=default_template,
        height=250,
        help="Use {% include 'partials/filename.txt' %} to insert blocks."
    )

    st.divider()

    # ---------------------------------------------------------------- #
    # Dynamic Variables (Key-Value List)
    # ---------------------------------------------------------------- #
    st.subheader("Dynamic Variables")
    st.caption("Define variables to replace `{{ keys }}` in your template.")

    # Header columns for the list
    h_col1, h_col2, h_col3 = st.columns([3, 4, 1])
    h_col1.markdown("**Variable Name**")
    h_col2.markdown("**Value**")

    vars_to_delete = []

    # Render existing variables from session state
    for i, var_dict in enumerate(st.session_state.dynamic_vars):
        col1, col2, col3 = st.columns([3, 4, 1])

        with col1:
            new_key = st.text_input(
                "Key", value=var_dict["key"], key=f"k_{i}", label_visibility="collapsed", placeholder="e.g., target_date")
        with col2:
            new_val = st.text_input(
                "Value", value=var_dict["value"], key=f"v_{i}", label_visibility="collapsed", placeholder="Enter value...")
        with col3:
            # Delete button for this row
            if st.button("❌", key=f"del_{i}", help="Remove this variable"):
                vars_to_delete.append(i)

        # Update session state with any typing changes
        st.session_state.dynamic_vars[i]["key"] = new_key
        st.session_state.dynamic_vars[i]["value"] = new_val

    # Process deletions (in reverse order to not mess up indexes)
    for i in reversed(vars_to_delete):
        st.session_state.dynamic_vars.pop(i)
        st.rerun()

    # Add new variable button
    if st.button("➕ Add Variable"):
        st.session_state.dynamic_vars.append({"key": "", "value": ""})
        st.rerun()

    # Convert the list of dicts into a flat dictionary for Jinja rendering
    variables_dict = {
        item["key"].strip(): item["value"]
        for item in st.session_state.dynamic_vars
        if item["key"].strip() != ""
    }

# ==================================================================== #
# RIGHT PANEL: Rendered Output
# ==================================================================== #
with right_panel:
    st.header("📄 Rendered Output")

    try:
        template = compiler.env.from_string(template_source)
        # Pass the constructed dictionary to the renderer
        rendered_prompt = template.render(**variables_dict)

        st.text_area(
            "Compiled Prompt Preview",
            value=rendered_prompt,
            height=450,
            label_visibility="collapsed"
        )

        st.download_button(
            label="💾 Download Compiled Prompt",
            data=rendered_prompt,
            file_name="compiled_workflow_prompt.txt",
            use_container_width=True
        )
    except Exception as exc:
        st.error(f"**Rendering Error:**\n{exc}")
        st.info(
            "Check if the partial filenames are correct and variable brackets {{ }} are closed properly.")
