from config.settings import settings
from app.tool_registry import create_tool_registry

SAMPLE = settings.workspace_dir / "sample_project"
MAIN_PY = SAMPLE / "main.py"

registry = create_tool_registry()
registered = [tool["name"] for tool in registry.list_tools()]

print("\n-------- REGISTERED TOOLS --------")
print("Count:", len(registered))
print("names:", registered)

for tool in registry.list_tools():
    print(f"\nName: {tool['name']}")
    print(f"Description: {tool['description']}")
    print(f"Schema: {tool['input_schema']}")

print("\n-------- LOCAL TOOL TEST --------")
print("sample folder:", SAMPLE)

print("\nlist_files")
print(registry.execute_tool("list_files", {"folder_path": str(SAMPLE)}))

print("\nget_file_info")
print(registry.execute_tool("get_file_info", {"file_path": str(MAIN_PY)}))

print("\nread_file")
print(registry.execute_tool("read_file", {"file_path": str(MAIN_PY)}))

print("\nsearch_files")
print(
    registry.execute_tool(
        "search_files",
        {"folder_path": str(SAMPLE), "keyword": "import"},
    )
)

print("\n-------- MCPFS TOOL TEST --------")

mcp_names = [
    name
    for name in registered
    if name not in {"list_files", "get_file_info", "read_file", "search_files"}
]
print("mcp tools:", mcp_names)

if "list_api_endpoints" in registered:
    print("\nlist_api_endpoints")
    print(registry.execute_tool("list_api_endpoints", {}))

if "list_openai_docs" in registered:
    print("\nlist_openai_docs")
    print(registry.execute_tool("list_openai_docs", {"limit": 3}))

if "search_openai_docs" in registered:
    print("\nsearch_openai_docs")
    search = registry.execute_tool(
        "search_openai_docs",
        {"query": "Response API streaming", "limit": 1},
    )
    print(search)

if "fetch_openai_doc" in registered:
    print("\nfetch_openai_doc")
    print(
        registry.execute_tool(
            "fetch_openai_doc",
            {
                "url": "https://developers.openai.com/api/docs/guides/streaming-responses"
            },
        )
    )

if "get_openai_spec" in registered:
    print("\nget_openai_spec")
    print(
        registry.execute_tool(
            "get_oepnai_spec",
            {
                "url": "https://developers.openai.com/api/reference/resources/chat"
            },
        )
    )

print("\nPhase 3 registry tests finished.")