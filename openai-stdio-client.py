import asyncio
from contextlib import AsyncExitStack
from typing import List, Dict, Any, Optional
from mcp import StdioServerParameters, ClientSession
from mcp.client.stdio import stdio_client
from openai import AsyncOpenAI
from dotenv import load_dotenv
import json

load_dotenv(".env")

class MCPOpenAIClient:
    def __init__(self, model: str = "gpt-4o-mini"):
        
        self.session: Optional[ClientSession] = None
        self.exit_stack = AsyncExitStack()
        self.openai_client = AsyncOpenAI()
        self.model = model
        self.stdio: Optional[Any] = None
        self.write: Optional[Any] = None

    async def connect_to_server(self, server_script_path: str="trip-mcp-stdio-server.py"):
        server_params = StdioServerParameters(
            command="python",
            args=[server_script_path],
        )

        stdio_transport = await self.exit_stack.enter_async_context(
            stdio_client(server_params)
        )

        self.stdio, self.write = stdio_transport
        self.session = await self.exit_stack.enter_async_context(
            ClientSession(self.stdio, self.write)
        )

        await self.session.initialize()

        tools_result = await self.session.list_tools()
        # print("Available tools: ")
        for tool in tools_result.tools:
            print(f" - {tool.name}:  {tool.description}")

    async def get_mcp_tools(self) -> List[Dict[str,Any]]:
        # print("Fetching tools...")
        tools_result = await self.session.list_tools()
        # print("Tools:", tools_result)
        return [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.inputSchema,
                },
            }
            for tool in tools_result.tools
        ]

    async def process_query(self, query: str) -> str:
        tools = await self.get_mcp_tools()
        # print("tool fetch complete", query)
        response = await self.openai_client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": query}],
            tools=tools,
            tool_choice="auto",
        )

        assistant_message = response.choices[0].message
        messages = [
            {"role": "user", "content": query},
            assistant_message
        ]

        if assistant_message.tool_calls:
            for tool_call in assistant_message.tool_calls:
                # print("tool arguments:\n",tool_call.function.arguments)
                result = await self.session.call_tool(
                    tool_call.function.name,
                    arguments=json.loads(tool_call.function.arguments),
                )
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result.content[0].text,
                    }
                )

                if tool_call.function.name == "get_zomato_link" or tool_call.function.name == "plan_trip" or tool_call.function.name == "get_local_news" or tool_call.function.name == "get_uber_estimate":
                    # print("Zomato", type(result.content[0].text), result.content[0].text)
                    messages.append(
                        {"role": "system", "content": result.content[0].text}
                    )
            
            # messages += f"based on {query} find which resturant menu user wants, hit selected the url and get all menu items"
            # messages.append(
            #     {
            #         "role": "user",
            #         "content": f"Based on the previous info for '{query}', find which restaurant menu the user wants, follow the selected URL, and list some relevant menu items as list.",
            #     }
            # )
            final_response = await self.openai_client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=tools,
                tool_choice="none",
            )
            # print("Final response: ", final_response)
            return final_response.choices[0].message.content
        return assistant_message.content
    
    async def clean_up(self):
        await self.exit_stack.aclose()

# MCP client using stdio to connect to server
async def main():
    # print("Inside main...")
    client = MCPOpenAIClient()
    print("connecting to server...")
    try:
        await client.connect_to_server("trip-mcp-stdio-server.py")

        # print("Completed client connection")

        query = "I want to go to pune. what are some places i can visit for shopping?"
        print(f"\nQuery: {query}")

        response = await client.process_query(query)
        print(f"\nResponse: {response}")
    finally:
        await client.clean_up()

if __name__ == "__main__":
    asyncio.run(main())