"""
STB Agent — Main Agent Logic
CLI-based AI assistant yang jalan offline di STB.
"""

import re
import json
from typing import List, Dict, Optional, Tuple

from .llm import LLMInterface
from .tools import TOOLS, get_tools_schema, call_tool
from .config import STBConfig


class STBAgent:
    """Main agent — handles conversation, tool calling, and memory."""
    
    def __init__(self, config: Optional[STBConfig] = None):
        self.config = config or STBConfig.load()
        self.llm = LLMInterface(
            model_path=self.config.model.path,
            n_ctx=self.config.model.n_ctx,
            n_threads=self.config.model.n_threads,
            n_gpu_layers=self.config.model.n_gpu_layers,
            temperature=self.config.model.temperature,
            top_p=self.config.model.top_p,
            max_tokens=self.config.model.max_tokens,
        )
        self.history: List[Dict[str, str]] = []
        self._build_system_prompt()
    
    def _build_system_prompt(self):
        """Build system prompt dengan tools schema."""
        tools_desc = get_tools_schema()
        self.system_prompt = f"""{self.config.agent.system_prompt}

## Available Tools

{tools_desc}

## How to Use Tools

When you need to use a tool, respond with EXACTLY this format:
```tool
{{"name": "tool_name", "args": {{"param1": "value1"}}}}
```

Important:
- Use tools when needed, don't make up information
- You can use multiple tools in sequence
- After getting tool results, explain them to the user
- Be concise — STB has limited resources"""
    
    def _parse_tool_call(self, response: str) -> Optional[Tuple[str, Dict]]:
        """Parse tool call dari response."""
        # Match ```tool ... ``` blocks
        pattern = r'```tool\s*\n(.*?)\n```'
        match = re.search(pattern, response, re.DOTALL)
        
        if not match:
            return None
        
        try:
            tool_data = json.loads(match.group(1))
            name = tool_data.get("name", "")
            args = tool_data.get("args", {})
            return name, args
        except json.JSONDecodeError:
            return None
    
    def _strip_tool_call(self, response: str) -> str:
        """Remove tool call dari response text."""
        pattern = r'```tool\s*\n.*?\n```'
        cleaned = re.sub(pattern, '', response, flags=re.DOTALL)
        return cleaned.strip()
    
    def _add_to_history(self, role: str, content: str):
        """Add message ke conversation history."""
        self.history.append({"role": role, "content": content})
        
        # Trim history kalo terlalu panjang
        max_msgs = self.config.agent.conversation_history
        if len(self.history) > max_msgs * 2:
            self.history = self.history[-(max_msgs * 2):]
    
    def _build_prompt(self, user_input: str) -> str:
        """Build full prompt dari history + user input."""
        prompt_parts = []
        
        # Add history
        for msg in self.history:
            role = msg["role"]
            content = msg["content"]
            if role == "user":
                prompt_parts.append(f"<|user|>\n{content}")
            elif role == "assistant":
                prompt_parts.append(f"<|assistant|>\n{content}")
            elif role == "tool":
                prompt_parts.append(f"<|tool_result|>\n{content}")
        
        # Add current user input
        prompt_parts.append(f"<|user|>\n{user_input}")
        prompt_parts.append(f"<|assistant|>\n")
        
        return "\n".join(prompt_parts)
    
    def process(self, user_input: str) -> str:
        """Process user input dan return response."""
        # Add user message ke history
        self._add_to_history("user", user_input)
        
        # Build prompt
        prompt = self._build_prompt(user_input)
        
        # Generate response
        print("🤔 Thinking...", end="", flush=True)
        response = self.llm.generate(prompt, system_prompt=self.system_prompt)
        print("\r", end="")  # Clear thinking message
        
        if response.startswith("Error:"):
            return response
        
        # Check for tool call
        tool_call = self._parse_tool_call(response)
        
        if tool_call:
            name, args = tool_call
            print(f"🔧 Using tool: {name}...")
            
            # Execute tool
            tool_result = call_tool(name, args)
            
            # Add tool result ke history
            self._add_to_history("tool", f"Tool '{name}' result:\n{tool_result}")
            
            # Generate follow-up response with tool result
            follow_up_prompt = self._build_prompt(f"Tool result: {tool_result}")
            print("🤔 Processing result...", end="", flush=True)
            final_response = self.llm.generate(follow_up_prompt, system_prompt=self.system_prompt)
            print("\r", end="")
            
            if final_response.startswith("Error:"):
                return f"Tool result: {tool_result}\n\n(Follow-up generation failed: {final_response})"
            
            # Clean response
            clean_response = self._strip_tool_call(final_response)
            self._add_to_history("assistant", clean_response)
            return clean_response
        
        # No tool call — return clean response
        clean_response = self._strip_tool_call(response)
        self._add_to_history("assistant", clean_response)
        return clean_response
    
    def reset(self):
        """Reset conversation history."""
        self.history.clear()
        print("🗑️  Conversation reset.")
    
    def save_history(self, path: str = "conversation.json"):
        """Save conversation history ke file."""
        with open(path, "w") as f:
            json.dump(self.history, f, indent=2)
        print(f"💾 History saved to {path}")
    
    def load_history(self, path: str = "conversation.json"):
        """Load conversation history dari file."""
        try:
            with open(path, "r") as f:
                self.history = json.load(f)
            print(f"📂 History loaded from {path}")
        except FileNotFoundError:
            print(f"⚠️  No history found at {path}")
