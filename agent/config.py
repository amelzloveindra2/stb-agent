"""
STB Agent — Configuration
"""

import os
import json
from dataclasses import dataclass, field
from typing import Optional

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "..", "config", "config.json")


@dataclass
class ModelConfig:
    name: str = "qwen2.5-0.5b"
    path: str = "./models/qwen2.5-0.5b-q4_k_m.gguf"
    n_ctx: int = 2048          # context window
    n_threads: int = 4         # CPU threads
    n_gpu_layers: int = 0      # GPU layers (0 = CPU only)
    temperature: float = 0.7
    top_p: float = 0.9
    max_tokens: int = 512


@dataclass
class AgentConfig:
    system_prompt: str = """You are a helpful AI assistant running offline on a Set-Top Box.
You can use tools to interact with the system. Be concise and helpful.
When you need to use a tool, respond with a JSON block like:
```tool
{"name": "tool_name", "args": {"param": "value"}}
```
Always respond in the same language as the user."""
    
    conversation_history: int = 10   # max messages to keep
    tool_retries: int = 2           # max tool call retries
    verbose: bool = False


@dataclass
class STBConfig:
    model: ModelConfig = field(default_factory=ModelConfig)
    agent: AgentConfig = field(default_factory=AgentConfig)
    
    @classmethod
    def load(cls, config_path: Optional[str] = None) -> "STBConfig":
        """Load config from JSON file."""
        path = config_path or CONFIG_PATH
        config = cls()
        
        if os.path.exists(path):
            with open(path, "r") as f:
                data = json.load(f)
            
            if "model" in data:
                for k, v in data["model"].items():
                    if hasattr(config.model, k):
                        setattr(config.model, k, v)
            
            if "agent" in data:
                for k, v in data["agent"].items():
                    if hasattr(config.agent, k):
                        setattr(config.agent, k, v)
        
        return config
    
    def save(self, config_path: Optional[str] = None):
        """Save config to JSON file."""
        path = config_path or CONFIG_PATH
        os.makedirs(os.path.dirname(path), exist_ok=True)
        
        data = {
            "model": {
                "name": self.model.name,
                "path": self.model.path,
                "n_ctx": self.model.n_ctx,
                "n_threads": self.model.n_threads,
                "n_gpu_layers": self.model.n_gpu_layers,
                "temperature": self.model.temperature,
                "top_p": self.model.top_p,
                "max_tokens": self.model.max_tokens,
            },
            "agent": {
                "system_prompt": self.agent.system_prompt,
                "conversation_history": self.agent.conversation_history,
                "tool_retries": self.agent.tool_retries,
                "verbose": self.agent.verbose,
            }
        }
        
        with open(path, "w") as f:
            json.dump(data, f, indent=2)
