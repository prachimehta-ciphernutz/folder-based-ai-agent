
from app.tools.mcpfs_tools import (
    list_mcp_tools,
    get_tool_help
)

tools = list_mcp_tools()

for tool_name in tools:
    print(f"\n{'=' * 50}")
    print("TOOL:", tool_name)
    print("=" * 50)

    try:
        print(get_tool_help(tool_name))
    except Exception as e:
        print("ERROR:", e)
