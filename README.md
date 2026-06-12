# Prompt Partial Compiler

A modular and testable prompt compiler that brings the Jinja2 `{% include "partials/..." %}` concept into prompt engineering.

It allows AI chatbots on platforms such as Valdya.net to generate final, structured prompts by assembling previously tested rule blocks (partials) like LEGO bricks, eliminating the need to rewrite long and rigid prompts every time.

## Folder Structure

```text
prompt_compiler/
├── partials/                  # Tested rule blocks focused on a single task
│   ├── notion_db.txt
│   ├── format_markdown.txt
│   ├── error_handling.txt
│   └── salesforce_crm.txt
├── templates/                 # Main templates with dynamic variables that include partials
│   ├── workflow_notion_export.j2
│   └── workflow_crm_summary.j2
├── compiler/
│   └── engine.py              # Prompt Compiler Engine (PromptCompiler class)
├── llm_client.py              # LLM invocation layer (real API or offline mock)
├── tests/
│   └── test_partials.py       # Prompt Unit Tests
├── api.py                     # FastAPI service that can be exposed as an external tool
├── app.py                     # Streamlit UI with three panels
└── requirements.txt
```

## Installation

```bash
cd prompt_compiler
pip install -r requirements.txt
```

For real model calls (optional):

```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

If this variable is not defined, the system automatically switches to **offline mock mode**.
The Test Console and unit tests can run without an API key for demo and development purposes.

## 1. Adding a Partial

Add a short, focused `.txt` or `.md` file to the `partials/` folder.

You can also use Jinja2 variables inside it, such as:

```jinja
{{ company_name }}
```

## 2. Creating a Template

Create a `.j2` file inside the `templates/` folder and include your partials:

```jinja
{% include "partials/notion_db.txt" %}
{% include "partials/format_markdown.txt" %}
{% include "partials/error_handling.txt" %}

TASK: Retrieve the records for {{ company_name }} on {{ target_date }}.
```

## 3. Compiling with Python

```python
from compiler.engine import PromptCompiler

compiler = PromptCompiler(base_dir="prompt_compiler")

# From a fixed template
prompt = compiler.compile(
    "workflow_notion_export.j2",
    variables={
        "company_name": "Valdya.net",
        "target_date": "2026-06-12",
        "employee_name": "Roni",
    },
)

# Workflow Builder approach: select partials directly
prompt = compiler.compile_from_partials(
    partial_names=[
        "notion_db.txt",
        "format_markdown.txt",
        "error_handling.txt",
    ],
    variables={
        "company_name": "Valdya.net",
        "target_date": "2026-06-12",
    },
    instruction="TASK: Retrieve the records for {{ company_name }} on {{ target_date }}.",
)
```

## 4. Running Unit Tests

```bash
pytest tests/test_partials.py -v
```

Each test runs a partial against a mock user input designed to mislead it and verifies whether mandatory keywords (e.g., `"Integration Error"`) appear in the AI response.

Partials that pass can be safely included in the system.

## 5. Running as an API

```bash
uvicorn api:app --reload --port 8000
```

Then:

```bash
curl -X POST http://localhost:8000/compile \
  -H "Content-Type: application/json" \
  -d '{"template_name": "workflow_notion_export.j2", "variables": {"company_name": "Valdya.net", "target_date": "2026-06-12", "employee_name": "Roni"}}'
```

## 6. User Interface (UI)

```bash
streamlit run app.py
```

- **Left panel**: Prompt Library — view, select, and add partials.
- **Center panel**: Flow Editor — combine selected partials and dynamic variables, preview the final prompt live, and download it as a `.txt` file.
- **Right panel**: Test Console — test the selected partial with mock input and see PASSED/FAILED results.

## Extension Ideas

- Add a separate file under `partials/` for every company-specific integration
  (e.g., `hubspot.txt`, `zendesk.txt`, `whatsapp_template.txt`).
- Add new scenarios for new partials to the `TEST_CASES` list in `tests/test_partials.py` and automatically validate every pull request by running `pytest` in CI.
- Call the `/compile-from-partials` endpoint in `api.py` directly from Valdya.net's chatbot orchestration layer to bring the "one include = entire rule set" experience into production.
