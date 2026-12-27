import asyncio
from mcp import Client


async def main():

    async with Client("http://127.0.0.1:8001/mcp") as client:

        # Available tools discover karna
        result = await client.list_tools()

        print("Available tools:")
        for tool in result.tools:
            print("Tool Name: ",tool.name)
            print("Tool Description: ",tool.description)

        print()

        # Tool execute karna all tools
        response = await client.call_tool(
            "search_restaurants",
            {"city": "New York"}
        )
        print(response)

        response = await client.call_tool(
            "greet",
            {"name": "Amisha"}
        )
        print(response)


asyncio.run(main())