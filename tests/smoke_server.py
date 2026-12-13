"""Start the server as an MCP client would (stdio) and list tools and commands."""
import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main() -> None:
    params = StdioServerParameters(command=sys.executable, args=["-m", "selfcoach_mcp.cli"])
    async with stdio_client(params) as (r, w), ClientSession(r, w) as s:
        await s.initialize()
        tools = (await s.list_tools()).tools
        prompts = (await s.list_prompts()).prompts
        print(f"{len(tools)} tools, {len(prompts)} commands")
        result = await s.get_prompt("today", {})
        assert "today_status" in result.messages[0].content.text
        status = await s.call_tool("today_status", {})
        print("today_status without login ->", ascii(status.content[0].text[:120]))


asyncio.run(main())
