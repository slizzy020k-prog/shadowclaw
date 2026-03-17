import asyncio
from shadowclaw.core.agent import Agent
from rich.console import Console
console = Console()

async def main():
    agent = Agent()
    
    # Send a fast-path command
    console.print("\n[bold]Testing Command: [/bold] 'list_skills'")
    result = agent.process("list_skills")
    
    print("\n[bold]Result Returned:[/bold]")
    print(result)
    print("\n[bold]Agent History Length:[/bold]", len(agent.messages))
    
    # We expect the agent to have intercepted the command, returning the string immediately
    # And we expect it bypassed the iteration loop (len should be low)

if __name__ == "__main__":
    asyncio.run(main())
