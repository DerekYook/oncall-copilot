from mcp.server.mcpserver import MCPServer

mcp = MCPServer("oncall-copilot")


@mcp.tool()
async def ping() -> str:
    """Health check."""
    return "pong"


if __name__ == "__main__":
    mcp.run()  # stdio


