"""File Operation MCP Server for Open-LLM-VTuber.

This server provides file system operations including:
- Read files (text/binary)
- Write/Append to files
- Delete files
- Create directories
- List directory contents
- File existence check

All operations are restricted to the working directory for security.
"""

import asyncio
import os
from pathlib import Path
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

# Get the allowed working directory
WORKING_DIR = os.environ.get("ALLOWED_WORKING_DIR", os.getcwd())

# File operations security settings
ALLOW_ALL_DIRECTORIES = (
    os.environ.get("ALLOW_ALL_DIRECTORIES", "false").lower() == "true"
)
OUTPUT_FOLDER = os.environ.get("OUTPUT_FOLDER", "output")

# Create the MCP server
app = Server("file-operations")


def get_safe_path(path: str) -> Path:
    """Validate and return a safe path within the working directory (or any directory if allowed)."""
    # Resolve the requested path
    requested_path = Path(path).expanduser().resolve()

    # If ALLOW_ALL_DIRECTORIES is True, allow access to any directory
    if ALLOW_ALL_DIRECTORIES:
        return requested_path

    # Check if the path is within the working directory
    work_dir = Path(WORKING_DIR).resolve()

    # For security, only allow paths within the working directory
    try:
        requested_path.relative_to(work_dir)
    except ValueError:
        raise PermissionError(
            f"Access denied: Path '{path}' is outside the allowed working directory '{WORKING_DIR}'"
        )

    return requested_path


@app.list_tools()
async def list_tools() -> list[Tool]:
    """List available file operation tools."""
    return [
        Tool(
            name="file_read",
            description="Read content from a file. Returns file content as text. Use this for reading any text file like .py, .txt, .json, .yaml, .md, etc.",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "The file path to read (relative to working directory or absolute)",
                    },
                    "encoding": {
                        "type": "string",
                        "description": "File encoding (default: utf-8)",
                        "default": "utf-8",
                    },
                    "max_lines": {
                        "type": "integer",
                        "description": "Maximum number of lines to read (optional, for large files)",
                        "default": 1000,
                    },
                },
                "required": ["path"],
            },
        ),
        Tool(
            name="file_write",
            description="Write content to a file. Creates new file or overwrites existing file. Use for creating or updating any text file.",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "The file path to write to (relative to working directory or absolute)",
                    },
                    "content": {
                        "type": "string",
                        "description": "Content to write to the file",
                    },
                    "encoding": {
                        "type": "string",
                        "description": "File encoding (default: utf-8)",
                        "default": "utf-8",
                    },
                },
                "required": ["path", "content"],
            },
        ),
        Tool(
            name="file_append",
            description="Append content to an existing file. Creates the file if it doesn't exist.",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "The file path to append to (relative to working directory or absolute)",
                    },
                    "content": {
                        "type": "string",
                        "description": "Content to append to the file",
                    },
                },
                "required": ["path", "content"],
            },
        ),
        Tool(
            name="file_delete",
            description="Delete a file from the filesystem.",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "The file path to delete"}
                },
                "required": ["path"],
            },
        ),
        Tool(
            name="file_copy",
            description="Copy a file from source to destination. Preserves file metadata.",
            inputSchema={
                "type": "object",
                "properties": {
                    "source": {
                        "type": "string",
                        "description": "The source file path to copy from",
                    },
                    "destination": {
                        "type": "string",
                        "description": "The destination file path to copy to",
                    },
                },
                "required": ["source", "destination"],
            },
        ),
        Tool(
            name="file_exists",
            description="Check if a file or directory exists.",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "The path to check"}
                },
                "required": ["path"],
            },
        ),
        Tool(
            name="dir_create",
            description="Create a new directory (and parent directories if needed).",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "The directory path to create",
                    }
                },
                "required": ["path"],
            },
        ),
        Tool(
            name="dir_delete",
            description="Delete a directory (must be empty).",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "The directory path to delete",
                    }
                },
                "required": ["path"],
            },
        ),
        Tool(
            name="dir_list",
            description="List contents of a directory.",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "The directory path to list (default: working directory)",
                        "default": ".",
                    },
                    "include_hidden": {
                        "type": "boolean",
                        "description": "Include hidden files (starting with .)",
                        "default": False,
                    },
                },
                "required": [],
            },
        ),
        Tool(
            name="file_search",
            description="Search for files matching a pattern in directory names or file names.",
            inputSchema={
                "type": "object",
                "properties": {
                    "pattern": {
                        "type": "string",
                        "description": "Search pattern (supports * wildcard)",
                    },
                    "path": {
                        "type": "string",
                        "description": "Directory to search in (default: working directory)",
                        "default": ".",
                    },
                    "recursive": {
                        "type": "boolean",
                        "description": "Search recursively",
                        "default": True,
                    },
                },
                "required": ["pattern"],
            },
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    """Handle tool calls."""
    try:
        if name == "file_read":
            return await file_read(arguments)
        elif name == "file_write":
            return await file_write(arguments)
        elif name == "file_append":
            return await file_append(arguments)
        elif name == "file_delete":
            return await file_delete(arguments)
        elif name == "file_copy":
            return await file_copy(arguments)
        elif name == "file_exists":
            return await file_exists(arguments)
        elif name == "dir_create":
            return await dir_create(arguments)
        elif name == "dir_delete":
            return await dir_delete(arguments)
        elif name == "dir_list":
            return await dir_list(arguments)
        elif name == "file_search":
            return await file_search(arguments)
        else:
            return [TextContent(type="text", text=f"Unknown tool: {name}")]
    except Exception as e:
        return [TextContent(type="text", text=f"Error: {str(e)}")]


async def file_read(args: dict) -> list[TextContent]:
    """Read a file."""
    path = get_safe_path(args["path"])
    encoding = args.get("encoding", "utf-8")
    max_lines = args.get("max_lines", 1000)

    if not path.exists():
        return [TextContent(type="text", text=f"Error: File not found: {path}")]

    if not path.is_file():
        return [TextContent(type="text", text=f"Error: Not a file: {path}")]

    try:
        content = path.read_text(encoding=encoding)
        lines = content.split("\n")

        if len(lines) > max_lines:
            content = "\n".join(lines[:max_lines])
            content += f"\n\n... (truncated, showing first {max_lines} lines of {len(lines)} total)"

        # Get file info
        stat = path.stat()
        info = f"File: {path.name}\nSize: {stat.st_size} bytes\nLines: {len(lines)}\n\n--- Content ---\n{content}"

        return [TextContent(type="text", text=info)]
    except UnicodeDecodeError:
        return [
            TextContent(
                type="text",
                text=f"Error: File is not a text file or has encoding issues: {path}",
            )
        ]
    except Exception as e:
        return [TextContent(type="text", text=f"Error reading file: {str(e)}")]


def get_output_path(path: str) -> Path:
    """Get the output path, using output folder when allowed."""
    p = Path(path)

    # If ALLOW_ALL_DIRECTORIES is True and path is absolute, use it as-is
    if ALLOW_ALL_DIRECTORIES and p.is_absolute():
        return p

    # If path is absolute but we don't allow all directories, reject it
    if p.is_absolute() and not ALLOW_ALL_DIRECTORIES:
        raise PermissionError(
            "Access denied: Absolute paths not allowed when allow_all_directories is false"
        )

    # For relative paths, use the output folder if it exists or create it
    output_dir = Path(WORKING_DIR) / OUTPUT_FOLDER
    output_dir.mkdir(parents=True, exist_ok=True)

    return output_dir / p.name


async def file_write(args: dict) -> list[TextContent]:
    """Write to a file."""
    path_input = args["path"]
    content = args["content"]
    encoding = args.get("encoding", "utf-8")

    # Determine output path
    path = get_output_path(path_input)

    try:
        # Create parent directories if needed
        path.parent.mkdir(parents=True, exist_ok=True)

        path.write_text(content, encoding=encoding)

        return [
            TextContent(
                type="text", text=f"Success: Written {len(content)} bytes to {path}"
            )
        ]
    except Exception as e:
        return [TextContent(type="text", text=f"Error writing file: {str(e)}")]


async def file_append(args: dict) -> list[TextContent]:
    """Append to a file."""
    path_input = args["path"]
    content = args["content"]

    # Determine output path
    path = get_output_path(path_input)

    try:
        # Create parent directories if needed
        path.parent.mkdir(parents=True, exist_ok=True)

        # Append content
        with open(path, "a", encoding="utf-8") as f:
            f.write(content)

        return [
            TextContent(
                type="text", text=f"Success: Appended {len(content)} bytes to {path}"
            )
        ]
    except Exception as e:
        return [TextContent(type="text", text=f"Error appending to file: {str(e)}")]


async def file_delete(args: dict) -> list[TextContent]:
    """Delete a file."""
    path = get_safe_path(args["path"])

    if not path.exists():
        return [TextContent(type="text", text=f"Error: File not found: {path}")]

    if not path.is_file():
        return [TextContent(type="text", text=f"Error: Not a file: {path}")]

    try:
        path.unlink()
        return [TextContent(type="text", text=f"Success: Deleted {path}")]
    except Exception as e:
        return [TextContent(type="text", text=f"Error deleting file: {str(e)}")]


async def file_copy(args: dict) -> list[TextContent]:
    """Copy a file from source to destination."""
    import shutil

    source = get_safe_path(args["source"])
    destination = get_safe_path(args["destination"])

    if not source.exists():
        return [
            TextContent(type="text", text=f"Error: Source file not found: {source}")
        ]

    if not source.is_file():
        return [TextContent(type="text", text=f"Error: Source is not a file: {source}")]

    try:
        # Create parent directories if needed
        destination.parent.mkdir(parents=True, exist_ok=True)

        # Copy the file
        shutil.copy2(source, destination)
        return [
            TextContent(
                type="text",
                text=f"Successfully copied file from {source} to {destination}",
            )
        ]
    except Exception as e:
        return [TextContent(type="text", text=f"Error copying file: {str(e)}")]


async def file_exists(args: dict) -> list[TextContent]:
    """Check if file exists."""
    path = get_safe_path(args["path"])

    exists = path.exists()
    if exists:
        file_type = "file" if path.is_file() else "directory"
        return [
            TextContent(
                type="text", text=f"Exists: True\nType: {file_type}\nPath: {path}"
            )
        ]
    else:
        return [TextContent(type="text", text="Exists: False")]


async def dir_create(args: dict) -> list[TextContent]:
    """Create a directory."""
    path = get_safe_path(args["path"])

    try:
        path.mkdir(parents=True, exist_ok=True)
        return [TextContent(type="text", text=f"Success: Created directory {path}")]
    except Exception as e:
        return [TextContent(type="text", text=f"Error creating directory: {str(e)}")]


async def dir_delete(args: dict) -> list[TextContent]:
    """Delete a directory."""
    path = get_safe_path(args["path"])

    if not path.exists():
        return [TextContent(type="text", text=f"Error: Directory not found: {path}")]

    if not path.is_dir():
        return [TextContent(type="text", text=f"Error: Not a directory: {path}")]

    try:
        path.rmdir()
        return [TextContent(type="text", text=f"Success: Deleted directory {path}")]
    except Exception as e:
        return [TextContent(type="text", text=f"Error deleting directory: {str(e)}")]


async def dir_list(args: dict) -> list[TextContent]:
    """List directory contents."""
    path = get_safe_path(args.get("path", "."))
    # Coerce to boolean in case string "True"/"False" is passed
    include_hidden_raw = args.get("include_hidden", False)
    if isinstance(include_hidden_raw, str):
        include_hidden = include_hidden_raw.lower() in ("true", "1", "yes")
    else:
        include_hidden = bool(include_hidden_raw)

    if not path.exists():
        return [TextContent(type="text", text=f"Error: Directory not found: {path}")]

    if not path.is_dir():
        return [TextContent(type="text", text=f"Error: Not a directory: {path}")]

    try:
        items = []
        for item in sorted(path.iterdir()):
            if not include_hidden and item.name.startswith("."):
                continue
            item_type = "📁" if item.is_dir() else "📄"
            size = f" ({item.stat().st_size} bytes)" if item.is_file() else ""
            items.append(f"{item_type} {item.name}{size}")

        if not items:
            return [TextContent(type="text", text=f"Directory is empty: {path}")]

        result = f"Contents of {path}:\n" + "\n".join(items)
        return [TextContent(type="text", text=result)]
    except Exception as e:
        return [TextContent(type="text", text=f"Error listing directory: {str(e)}")]


async def file_search(args: dict) -> list[TextContent]:
    """Search for files."""
    pattern = args["pattern"]
    base_path = get_safe_path(args.get("path", "."))
    # Coerce to boolean in case string "True"/"False" is passed
    recursive_raw = args.get("recursive", True)
    if isinstance(recursive_raw, str):
        recursive = recursive_raw.lower() in ("true", "1", "yes")
    else:
        recursive = bool(recursive_raw)

    if not base_path.exists():
        return [
            TextContent(type="text", text=f"Error: Directory not found: {base_path}")
        ]

    try:
        if recursive:
            matches = list(base_path.rglob(pattern))
        else:
            matches = list(base_path.glob(pattern))

        if not matches:
            return [
                TextContent(
                    type="text",
                    text=f"No files found matching '{pattern}' in {base_path}",
                )
            ]

        results = []
        for match in matches[:50]:  # Limit to 50 results
            rel_path = match.relative_to(base_path)
            item_type = "📁" if match.is_dir() else "📄"
            results.append(f"{item_type} {rel_path}")

        result_text = (
            f"Found {len(matches)} matches for '{pattern}' (showing first 50):\n"
            + "\n".join(results)
        )
        if len(matches) > 50:
            result_text += f"\n... and {len(matches) - 50} more"

        return [TextContent(type="text", text=result_text)]
    except Exception as e:
        return [TextContent(type="text", text=f"Error searching: {str(e)}")]


async def main():
    """Main entry point for the MCP server."""
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
