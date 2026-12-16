import json
import subprocess
from pathlib import Path 

from config.settings import settings

def get_mcpfs_mount() -> Path:
    return settings.mcpfs_mount_dir

def get_tools_dir() -> Path:
    return settings.mcpfs_tools_dir

def list_mcp_tools():
    """
    List tools exposed by the mounted MCP server.
    """
    tools_dir = get_tools_dir()

    if not tools_dir.is_dir():
        raise RuntimeError(f"MCPFS tools directory is not mounted: {tools_dir}")

    return sorted(
        path.name
        for path in tools_dir.iterdir()
        if path.is_file() and path.parent == tools_dir
    )

def get_tool_help(tool_name: str):
    """Get the documentation and input schema of a tool."""

    tools_dir = get_tools_dir()
    tool_path = tools_dir / tool_name

    if tool_path.parent.resolve() != tools_dir.resolve():
        raise ValueError("Invalid tool name.")

    if not tool_path.is_file():
        raise FileNotFoundError(f"Tool not found: {tool_name}")

    result = subprocess.run(
        [str(tool_path), "--help"],
        capture_output=True,
        text=True,
        timeout=30
    )

    if result.returncode != 0:
        raise RuntimeError(result.stderr or result.stdout)

    return result.stdout

def call_mcp_tool(tool_name: str, arguments:dict):
    """Execute an MCPFS tool and return its result."""

    tools_dir = get_tools_dir()
    tool_path = tools_dir / tool_name

    if tool_path.parent.resolve() != tools_dir.resolve():
        raise ValueError("Invalid tool name.")

    if not tool_path.is_file():
        raise FileNotFoundError(f"Tool not found: {tool_name}")

    if not isinstance(arguments, dict):
        raise TypeError("Tool arguments must be a dictionary.")

    result = subprocess.run(
        [
            str(tool_path),
            "--pretty",
            json.dumps(arguments)
        ],
        capture_output=True,
        text=True,
        timeout=60
    )

    if result.returncode != 0:
        raise RuntimeError(result.stderr or result.stdout)

    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        return {"raw_output": result.stdout}