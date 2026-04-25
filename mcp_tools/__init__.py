# MCP Tools Package
# Custom MCP servers for Open-LLM-VTuber

from .file_server import main as file_server_main
from .web_server import main as web_server_main

__all__ = ["file_server_main", "web_server_main"]
