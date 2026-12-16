from app.tools.local_files import (
    list_files,
    get_file_info,
    read_file,
    search_files
)

from app.tools.mcpfs_tools import (
    call_mcp_tool,
    list_mcp_tools,
    get_tool_help,
)
from app.tools.mcpfs_schema import parse_mcp_tool_help
from app.utils.logger import get_logger

logger = get_logger(__name__)


class ToolRegistry:

    def __init__(self):
        self.tools = {}

    def register_tool(
        self,
        name: str,
        description: str,
        input_schema: dict,
        handler,
    ):
        if name in self.tools:
            raise ValueError(f"Tool already registered: {name}")

        self.tools[name] = {
            "name": name,
            "description": description,
            "input_schema": input_schema,
            "handler": handler,
        }

    def list_tools(self):
        return [
            {
                "name": tool["name"],
                "description": tool["description"],
                "input_schema": tool["input_schema"]
            }
            for tool in self.tools.values()
        ]

    def execute_tool(self, name: str, arguments: dict):

        if name not in self.tools:
            raise ValueError(f"Unknown tool: {name}")

        if not isinstance(arguments, dict):
            raise TypeError("Tool arguments must be a dictionary.")

        tool = self.tools[name]
        schema = tool["input_schema"]

        properties = schema.get("properties", {})
        required = schema.get("required", [])

        # Validate required arguments
        for field in required:
            if field not in arguments:
                raise ValueError(
                    f"Missing required argument: {field}"
                )

        # Reject unexpected arguments
        if schema.get("additionalProperties") is False:
            unknown = set(arguments) - set(properties)

            if unknown:
                raise ValueError(
                    f"Unexpected arguments: {unknown}"
                )

        # Validate argument types and basic constraints
        for field, value in arguments.items():

            if field not in properties:
                continue

            field_schema = properties[field]
            expected = field_schema.get("type")

            if expected == "string":
                if not isinstance(value, str):
                    raise TypeError(f"{field} must be a string.")

                if len(value) < field_schema.get("minLength", 0):
                    raise ValueError(
                        f"{field} is shorter than the minimum length."
                    )

            elif expected == "integer":
                if type(value) is not int:
                    raise TypeError(f"{field} must be an integer.")

                if value < field_schema.get("minimum", value):
                    raise ValueError(f"{field} is below the minimum.")

                if value > field_schema.get("maximum", value):
                    raise ValueError(f"{field} exceeds the maximum.")

            elif expected == "boolean":
                if not isinstance(value, bool):
                    raise TypeError(f"{field} must be a boolean.")

            elif expected == "array":
                if not isinstance(value, list):
                    raise TypeError(f"{field} must be a list.")

                item_type = field_schema.get("items", {}).get("type")

                if item_type == "string":
                    if not all(isinstance(item, str) for item in value):
                        raise TypeError(
                            f"Every item in {field} must be a string."
                        )

        return tool["handler"](arguments)

def _register_local_tools(registry: ToolRegistry) -> None:
    # --------------------------------
    # LOCAL FILESYSTEM TOOLS
    # --------------------------------

    registry.register_tool(
        name="list_files",
        description="Scan a folder and list files and directories.",
        input_schema={
            "type": "object",
            "properties": {
                "folder_path": {"type": "string"}
            },
            "required": ["folder_path"],
            "additionalProperties": False,
        },
        handler=lambda args: list_files(args["folder_path"]),
    )

    registry.register_tool(
        name="get_file_info",
        description="Get information about a file.",
        input_schema={
            "type": "object",
            "properties": {
                "file_path": {"type": "string"}
            },
            "required": ["file_path"],
            "additionalProperties": False,
        },
        handler=lambda args: get_file_info(args["file_path"]),
    )

    registry.register_tool(
        name="read_file",
        description="Read the content of a supported text file.",
        input_schema={
            "type": "object",
            "properties": {
                "file_path": {"type": "string"}
            },
            "required": ["file_path"],
            "additionalProperties": False
        },
        handler=lambda args: read_file(args["file_path"])
    )

    registry.register_tool(
        name="search_files",
        description="Search for a keyword inside project files.",
        input_schema={
            "type": "object",
            "properties": {
                "folder_path": {"type": "string"},
                "keyword": {"type": "string"}
            },
            "required": ["folder_path", "keyword"],
            "additionalProperties": False
        },
        handler=lambda args: search_files(
            args["folder_path"],
            args["keyword"]
        )
    )

# --------------------------------
# MCPFS TOOLS
# --------------------------------
def _register_mcpfs_tools(registry: ToolRegistry) -> None:
    try:
        tool_names = list_mcp_tools()
    except Exception as exc:
        logger.warning("MCPFS tools not registered: %s", exc)
        return

    for tool_name in tool_names:
        try:
            help_text = get_tool_help(tool_name)
            parsed = parse_mcp_tool_help(help_text)

            registry.register_tool(
                name=parsed["name"],
                description=parsed["description"],
                input_schema=parsed["input_schema"],
                handler=lambda args, name=parsed["name"]: call_mcp_tool(
                    name,
                    args,
                ),
            )
            logger.info("Registered MCPFS tool: %s", parsed["name"])

        except Exception as exc:
            logger.warning(
                "Skipping MCPFS tool %s: %s",
                tool_name,
                exc,
            )

def create_tool_registry() -> ToolRegistry:
    registry = ToolRegistry()
    _register_local_tools(registry)
    _register_mcpfs_tools(registry)
    return registry