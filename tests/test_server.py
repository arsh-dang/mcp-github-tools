from fastmcp import Client

from my_mcp.server import mcp


async def test_registers_exactly_two_tools_with_useful_docstrings() -> None:
    async with Client(mcp) as client:
        tools = {t.name: t for t in await client.list_tools()}
    assert set(tools) == {"repo_stats", "latest_issues"}
    for tool in tools.values():
        desc = (tool.description or "").lower()
        assert "use when" in desc
        assert "returns" in desc


async def test_tools_are_annotated_read_only_and_open_world() -> None:
    async with Client(mcp) as client:
        tools = await client.list_tools()
    assert tools
    for tool in tools:
        assert tool.annotations is not None
        assert tool.annotations.readOnlyHint is True
        assert tool.annotations.openWorldHint is True
