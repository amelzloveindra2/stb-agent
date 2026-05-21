#!/usr/bin/env python3
"""
STB Agent — Entry Point
Offline AI Assistant for Set-Top Box

Usage:
    python3 run.py              # Start interactive chat
    python3 run.py --info       # Show system info
    python3 run.py --reset      # Reset conversation
    python3 run.py --config     # Show config
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agent import STBAgent, STBConfig


BANNER = """
╔══════════════════════════════════════════════╗
║  🤖 STB Agent v0.1.0                       ║
║  Offline AI Assistant for Set-Top Box       ║
║                                              ║
║  Type 'help' for commands, 'quit' to exit   ║
╚══════════════════════════════════════════════╝
"""

HELP_TEXT = """
📋 Commands:
  help     — Show this help
  reset    — Reset conversation history
  save     — Save conversation to file
  load     — Load conversation from file
  config   — Show current config
  tools    — List available tools
  info     — Show system info
  quit     — Exit agent
"""


def print_color(text: str, color: str = "white"):
    """Print with color."""
    colors = {
        "green": "\033[92m",
        "yellow": "\033[93m",
        "red": "\033[91m",
        "cyan": "\033[96m",
        "white": "\033[0m",
        "bold": "\033[1m",
    }
    code = colors.get(color, "")
    print(f"{code}{text}\033[0m")


def main():
    """Main loop."""
    print(BANNER)
    
    # Load config
    config = STBConfig.load()
    
    # Check for CLI args
    if len(sys.argv) > 1:
        arg = sys.argv[1]
        
        if arg == "--info":
            from agent.tools import get_system_info
            print(get_system_info())
            return
        
        elif arg == "--config":
            print(f"Model: {config.model.name}")
            print(f"Path: {config.model.path}")
            print(f"Context: {config.model.n_ctx}")
            print(f"Threads: {config.model.n_threads}")
            print(f"Temperature: {config.model.temperature}")
            return
        
        elif arg == "--reset":
            if os.path.exists("conversation.json"):
                os.remove("conversation.json")
                print("🗑️  Conversation history deleted.")
            return
    
    # Initialize agent
    print_color("🔧 Initializing agent...", "cyan")
    agent = STBAgent(config)
    
    # Try to load previous conversation
    if os.path.exists("conversation.json"):
        agent.load_history("conversation.json")
    
    print_color("✅ Agent ready!\n", "green")
    
    # Main chat loop
    while True:
        try:
            user_input = input("\033[92mYou:\033[0m ").strip()
            
            if not user_input:
                continue
            
            # Handle commands
            cmd = user_input.lower()
            
            if cmd in ("quit", "exit", "q"):
                print_color("\n👋 Goodbye!", "yellow")
                agent.save_history("conversation.json")
                break
            
            elif cmd == "help":
                print(HELP_TEXT)
                continue
            
            elif cmd == "reset":
                agent.reset()
                continue
            
            elif cmd == "save":
                agent.save_history("conversation.json")
                continue
            
            elif cmd == "load":
                agent.load_history("conversation.json")
                continue
            
            elif cmd == "config":
                print(f"Model: {config.model.name}")
                print(f"Path: {config.model.path}")
                continue
            
            elif cmd == "tools":
                from agent.tools import TOOLS
                print("\n🔧 Available tools:")
                for name, info in TOOLS.items():
                    print(f"  • {name}: {info['description']}")
                print()
                continue
            
            elif cmd == "info":
                from agent.tools import get_system_info
                print(get_system_info())
                continue
            
            # Process with agent
            response = agent.process(user_input)
            
            print(f"\n\033[96mAgent:\033[0m {response}\n")
            
            # Auto-save every 5 messages
            if len(agent.history) % 10 == 0:
                agent.save_history("conversation.json")
        
        except KeyboardInterrupt:
            print_color("\n\n👋 Interrupted. Saving...", "yellow")
            agent.save_history("conversation.json")
            break
        
        except EOFError:
            break


if __name__ == "__main__":
    main()
