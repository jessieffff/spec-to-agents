# Copyright (c) Microsoft. All rights reserved.

"""MCP (Model Context Protocol) tools integration."""

from agent_framework import MCPStdioTool, ToolProtocol


def create_mcp_tool_instances() -> dict[str, ToolProtocol]:
    """
    Create MCP tool instances for framework-managed lifecycle.

    Tools are NOT connected when created. They connect lazily on first use
    via __aenter__() and cleanup automatically via:
    - DevUI mode: DevUI's _cleanup_entities() calls tool.close()
    - Console mode: ChatAgent's exit stack manages __aenter__/__aexit__

    Returns
    -------
    dict[str, ToolProtocol]
        Dictionary of MCP tool instances (not connected yet)
        Keys:
        - "sequential-thinking": MCP sequential thinking tool for advanced reasoning

    Example
    -------
    Used with Singleton provider in DI container::

        class AppContainer(containers.DeclarativeContainer):
            global_tools = providers.Singleton(create_mcp_tool_instances)


        container = AppContainer()
        tools = container.global_tools()  # Get tool instances
        # Framework manages lifecycle from here

    Notes
    -----
    The MCP tools require async context management (__aenter__/__aexit__)
    for connection establishment and cleanup. This function creates the
    tool instances but does NOT connect them. The framework (Agent Framework
    or DevUI) handles the connection lifecycle automatically.
    """
    # TODO: Exercise 3 - Create MCP sequential thinking tool instance
    # Exercise 3 - Create MCP sequential thinking tool instance

    # Create MCP tool instance (not connected)
    sequential_thinking_tool = MCPStdioTool(
        name="sequential-thinking", 
        command="npx", 
        args=["-y", "@modelcontextprotocol/server-sequential-thinking"]
    )

    # Return tools dict for injection (framework manages lifecycle)
    return {"sequential-thinking": sequential_thinking_tool}

__all__ = ["create_mcp_tool_instances"]

# MCP Tool Integration Notes

# MCPStdioTool:
# Connects to MCP servers via stdio (standard input/output)
# name: Identifier used to reference the tool (e.g., global_tools.get("sequential-thinking"))
# command: Process to launch (npx = Node.js package runner)
# args: Command arguments - ["-y", "@modelcontextprotocol/server-sequential-thinking"] means:
# -y: Auto-confirm package installation
# @modelcontextprotocol/server-sequential-thinking: Official MCP sequential thinking server

# Sequential Thinking Capabilities: Helps agents with complex multi-step reasoning:
# Budget Analyst: "Compare 3 allocation strategies: venue-focused vs balanced vs experience-focused"
# Venue Specialist: "Evaluate venue options across capacity, location, cost, and amenities"
# Logistics Manager: "Plan timeline considering setup, event flow, vendor coordination, and breakdown"

# Framework-Managed Lifecycle: Notice there's NO async with context manager here - that's intentional!
# Tool Creation (this function): Creates tool instance but does NOT connect to MCP server
# Lazy Connection: Framework connects automatically on first use via __aenter__()
# Automatic Cleanup: Framework handles disconnection via:
# DevUI mode: _cleanup_entities() calls tool.close()
# Console mode: ChatAgent exit stack manages lifecycle
# You never manually start/stop the MCP server - the framework handles it!

# Dictionary Return Pattern: Returning dict[str, ToolProtocol] allows:
# Multiple MCP tools in one place (future: add more tools like "memory-tool", "filesystem-tool")
# Easy lookup by name: global_tools.get("sequential-thinking")
# Injection via DI container as global_tools parameter

# MCP Tool Types: There are three MCP tool types depending on communication protocol:
# MCPStdioTool: Uses stdio (standard input/output) - what we're using
# MCPStreamableHTTPTool: Uses HTTP/SSE for streaming responses
# MCPWebsocketTool: Uses WebSockets for bidirectional communication

# Understanding the Architecture
# Dependency Injection Container (container.py)
#     ↓
# global_tools = Singleton(create_mcp_tool_instances)
#     ↓
# Returns: {"sequential-thinking": MCPStdioTool(...)}
#     ↓
# Injected into: All agent create_agent() functions
#     ↓
# if global_tools.get("sequential-thinking"):
#     agent_tools.append(global_tools["sequential-thinking"])
#     ↓
# Framework connects MCP server on first agent.run()
# Key Insight: This pattern (create → inject → lazy connect) means:
# No overhead if agents don't use the tool
# Automatic cleanup prevents resource leaks
# Shared tool instance across all agents (efficient)