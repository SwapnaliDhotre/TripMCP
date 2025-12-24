import asyncio
from mcp import ClientSession
from mcp.client.sse import sse_client

# MCP client using sse to connect to server
async def main():
    async with sse_client("http://localhost:8000/sse") as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            tools_result = await session.list_tools()
            print("Available tools: ", tools_result)
            for tool in tools_result.tools:
                print(f" - {tool.name}:  {tool.description}")

            result = await session.call_tool(
                "get_zomato_link",
                arguments={"restaurant_name": "aroma"})
            print(result.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())