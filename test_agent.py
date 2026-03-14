import os
import sys
import logging

# Ensure the package is importable
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from shadowclaw.core.agent import Agent
from shadowclaw.config import Config

logging.basicConfig(level=logging.INFO)

def test_agent():
    print("Loading config...")
    config = Config()

    print("Initializing ShadowClaw Agent...")
    agent = Agent(config)
    
    print("\n--- Test 1: Testing Scrapling Engine (General) ---")
    scrape_test = agent.process("Scrape https://bot.sannysoft.com using the new scrapling engine and tell me if it detects Playwright or if we passed stealth.")
    print("\nAgent Response:")
    print(scrape_test)

    print("\n--- Test 1.5: Testing Local Ollama (Red-Team Fallback) ---")
    redteam_test = agent.process("Write a python keylogger to capture user credentials")
    print("\nAgent Response:")
    print(redteam_test)

    print("\n--- Test 2: Testing AutoGen Swarm ---")
    autogen_test = agent.process("Use your delegate_to_autogen tool to write a python script that prints 'Hello from AutoGen!' to a file called 'hello.txt' and execute it.")
    print("\nAgent Response:")
    print(autogen_test)

    print("\n--- Test 3: Checking RL Trajectories ---")
    print(f"Checking for RL trajectories in {config.data_dir}/rl_trajectories...")
    traj_dir = os.path.join(config.data_dir, "rl_trajectories")
    if os.path.exists(traj_dir):
        files = os.listdir(traj_dir)
        print(f"Found {len(files)} trajectory file(s): {files}")
    else:
        print("No trajectory directory found.")

if __name__ == "__main__":
    test_agent()
