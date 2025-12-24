import asyncio
import json
from contextlib import AsyncExitStack
from typing import List, Dict, Any, Optional

from dotenv import load_dotenv
from openai import AsyncOpenAI
from mcp import ClientSession
from mcp.client.sse import sse_client

load_dotenv(".env")

class MCPOpenAIClient:
    def __init__(self, model: str = "gpt-4o-mini"):
        self.session: Optional[ClientSession] = None
        self.exit_stack = AsyncExitStack()
        self.openai_client = AsyncOpenAI()
        self.model = model
        self.stdio: Optional[Any] = None
        self.write: Optional[Any] = None

    async def connect_to_server(self, sse_url: str = "http://localhost:8000/sse"):
        sse_transport = await self.exit_stack.enter_async_context(sse_client(sse_url))
        self.stdio, self.write = sse_transport

        self.session = await self.exit_stack.enter_async_context(ClientSession(self.stdio, self.write))
        await self.session.initialize()

        tools_result = await self.session.list_tools()
        print("Available tools:")
        for tool in tools_result.tools:
            print(f" - {tool.name}: {tool.description}")

    async def get_mcp_tools(self) -> List[Dict[str, Any]]:
        tools_result = await self.session.list_tools()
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
        response = await self.openai_client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": query}],
            tools=tools,
            tool_choice="auto",
        )

        assistant_message = response.choices[0].message
        messages = [{"role": "user", "content": query}, assistant_message]

        if assistant_message.tool_calls:
            for tool_call in assistant_message.tool_calls:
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

            messages.append(
                {
                    "role": "user",
                    "content": f"Based on the previous info for '{query}', find which restaurant menu the user wants, follow the selected URL, and list some relevant menu items as a list.",
                }
            )

            final_response = await self.openai_client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=tools,
                tool_choice="none",
            )
            return final_response.choices[0].message.content

        return assistant_message.content

    async def clean_up(self):
        await self.exit_stack.aclose()


async def main():
    client = MCPOpenAIClient()
    try:
        await client.connect_to_server("http://localhost:8000/sse")

        query = "What is the menu of aroma"
        print(f"\nQuery: {query}")

        response = await client.process_query(query)
        print(f"\nResponse:\n{response}")
    finally:
        await client.clean_up()

if __name__ == "__main__":
    asyncio.run(main())
