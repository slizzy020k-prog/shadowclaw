import asyncio
from shadowclaw.core.agent import Agent

async def main():
    agent = Agent()
    print("Registered Tools:", agent.tools.tool_names)
    try:
        res = agent.tools.execute("list_tools", {})
        print("list_tools output:", res)
    except Exception as e:
        print("list_tools error:", e)

    try:
        res = agent.tools.execute("mcp_list_tools", {})
        print("mcp_list_tools output:", res)
    except Exception as e:
        print("mcp_list_tools error:", e)

    try:
        res = agent.tools.execute("search_memory", {})
        print("search_memory output:", res)
    except Exception as e:
        print("search_memory error:", e)

if __name__ == "__main__":
    asyncio.run(main())
