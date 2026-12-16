import re
from typing import Any

def parse_mcp_tool_help(help_text: str) -> dict[str, Any]:
    """
    Parse mcpfs `--help` text into name, description, and JSON input schema.

    Expected sections include NAME and INPUT SCHEMA, for example:

        NAME 
            search_openai_docs
            Search official OpenAI documentation.
        
        INPUT SCHEMA
            --query (required) string
                minLength 1
            --limit (optional) integer
                minimum 1
                maximum 50
    """
    name = _parse_name(help_text)
    description = _parse_description(help_text, name)
    input_schema = _parse_input_schema(help_text)

    return {
        "name": name,
        "description": description,
        "input_schema": input_schema,
    }

def _parse_name(help_text: str) -> str:
    match = re.search(
        r"^NAME\s*\n\s*([A-Za-z0-9_\-]+)",
        help_text,
        flags=re.MULTILINE,
    )
    if not match:
        raise ValueError("Could not parse tool name from --help output.")
    return match.group(1).strip()

def _parse_description(help_text: str, tool_name: str) -> str:
    match = re.search(
        r"^NAME\s*\n\s*" + re.escape(tool_name) + r"\s*\n(.*?)(?=\n[A-Z][A-Z ]+\n|\Z)",
        help_text,
        flags=re.MULTILINE | re.DOTALL,
    )
    if not match:
        return f"MCPFS tool: {tool_name}"

    lines = [line.strip() for line in match.group(1).splitlines()]
    lines = [line for line in lines if line]

    if not lines:
        return f"MCPFS tool: {tool_name}"

    return " ".join(lines)

def _parse_input_schema(help_text: str) -> dict[str, Any]:
    match = re.search(
        r"^INPUT SCHEMA\s*\n(.*?)(?=\nOUTPUT SCHEMA\b|\n[A-Z][A-Z ]+\n|\Z)",
        help_text,
        flags=re.MULTILINE | re.DOTALL,   
    )

    properties: dict[str, Any] = {}
    required: list[str] = []

    if not match:
        return {
            "type": "object",
            "properties": properties,
            "required": required,
            "additionalProperties": False,
        }

    block = match.group(1)
    current_field: str | None = None

    for raw_line in block.splitlines():
        line = raw_line.strip()
        
        if not line.strip():
            continue

        field_match = re.match(
            r"^\s*--([A-Za-z0-9_]+)\s+\((required|optional)\)\s+(.+)$",
            line,
        )
        if field_match:
            field_name = field_match.group(1)
            requirement = field_match.group(2)
            type_part = field_match.group(3).strip()

            field_schema = _type_to_schema(type_part)
            properties[field_name] = field_schema
            current_field = field_name

            if requirement == "required":
                required.append(field_name)
            continue

        if current_field is None:
            continue
        
        constraint_match = re.match(
            r"^\s*(minimum|maximum|minLength|maxLength)\s+(.+)$",
            line,
        )
        if constraint_match:
            key = constraint_match.group(1)
            raw_value = constraint_match.group(2).strip()
            properties[current_field][key] = _parse_constraint_value(key, raw_value)

    return {
        "type": "object",
        "properties": properties,
        "required": required,
        "additionalProperties": False,
    }


def _type_to_schema(type_part: str) -> dict[str, Any]:
    normalized = type_part.strip().lower()

    if normalized.startswith("array"):
        item_type = "string"
        item_match = re.search(r"array(?:\s+of)?\s+(\w+)", normalized)

        if item_match:
            item_type = item_match.group(1)
        return {
            "type": "array",
            "items": {"type": item_type},
        }

    if normalized in {"string", "integer", "number", "boolean", "object"}:
        return {"type": normalized}

    return {"type": "string"}

def _parse_constraint_value(key: str, raw_value: str):
    if key in {"minimum", "maximum", "minLength", "maxLength"}:
        try:
            if "." in raw_value:
                return float(raw_value)
            return int(raw_value)
        except ValueError:
            return raw_value
    return raw_value