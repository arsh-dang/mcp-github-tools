from fastmcp import FastMCP

from my_mcp.tools.latest_issues import latest_issues
from my_mcp.tools.repo_stats import repo_stats

mcp = FastMCP("mcp-github-tools")
mcp.tool(repo_stats)
mcp.tool(latest_issues)

if __name__ == "__main__":
    mcp.run(transport="stdio")
