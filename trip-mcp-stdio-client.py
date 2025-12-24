import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    print("starting main...")
    server_parameters = StdioServerParameters(
        command="python",
        args=["trip-mcp-stdio-server.py"],
    )
    print("Setting client...")
    async with stdio_client(server_parameters) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            print("initializing session...")
            await session.initialize()

            print("getting tools list...")
            tools_result = await session.list_tools()
            print("Available tools: ")
            for tool in tools_result.tools:
                print(f" - {tool.name}:  {tool.description}")

            result = await session.call_tool(
                "plan_trip",
               arguments={
                    "args": {
                        "stops": [
                            "Shinjuku Gyoen National Garden, Tokyo",
                            "Imperial Palace, Tokyo",
                            "Mount Fuji 5th Station"
                        ],
                        "origin": "Tokyo Station, Tokyo, Japan",
                        "destination": "Fujiyoshida, Yamanashi, Japan",
                        "travel_mode": "driving"
                    }
                }
            )
            
            print(result.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())