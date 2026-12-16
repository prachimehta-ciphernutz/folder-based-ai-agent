from tools.mcpfs_tools import (
    list_mcp_tools,
    get_tool_help,
    call_mcp_tool
)

print("\n-------- AVAILABLE MCP TOOLS --------")

tools = list_mcp_tools()
print(tools)

print("\n-------- TOOL DOCUMENTATION --------")

help_text = get_tool_help("search_openai_docs")
print(help_text)

print("\n-------- MCP TOOL EXECUTION --------")

response = call_mcp_tool(
    "search_openai_docs",
    {
        "query": "Responses API streaming",
        "limit": 1
    }
)

print(response)



