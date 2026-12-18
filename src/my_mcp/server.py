from fastmcp import FastMCP

from my_mcp.tools.latest_issues import latest_issues
from my_mcp.tools.repo_stats import repo_stats

mcp = FastMCP("mcp-github-tools")
# Both tools only read from the public GitHub API: no writes, and they reach outside the server.
READ_ONLY_OPEN_WORLD = {"readOnlyHint": True, "openWorldHint": True}

mcp.tool(repo_stats, annotations=READ_ONLY_OPEN_WORLD)
mcp.tool(latest_issues, annotations=READ_ONLY_OPEN_WORLD)

if __name__ == "__main__":
    mcp.run(transport="stdio")
