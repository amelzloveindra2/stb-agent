"""STB Agent — Offline AI Assistant for Set-Top Box"""

from .stb_agent import STBAgent
from .config import STBConfig
from .llm import LLMInterface
from .tools import tool, TOOLS, get_tools_schema, call_tool

__version__ = "0.1.0"
__all__ = ["STBAgent", "STBConfig", "LLMInterface", "tool", "TOOLS", "get_tools_schema", "call_tool"]
