# Copyright (c) Microsoft. All rights reserved.

from typing import Any

from agent_framework import BaseChatClient, ChatAgent, ToolProtocol
from dependency_injector.wiring import Provide, inject

from spec_to_agents.models.messages import SpecialistOutput
from spec_to_agents.prompts import venue_specialist
from spec_to_agents.tools import web_search


@inject
def create_agent(
    client: BaseChatClient = Provide["client"],
    global_tools: dict[str, ToolProtocol] = Provide["global_tools"],
    model_config: dict[str, Any] = Provide["model_config"],
) -> ChatAgent:
    """
    Create Venue Specialist agent for event planning workflow.

    IMPORTANT: This function uses dependency injection. ALL parameters are
    automatically injected via the DI container. DO NOT pass any arguments
    when calling this function.

    Usage
    -----
    After container is wired:
        agent = venue_specialist.create_agent()  # No arguments - DI handles it!

    Parameters
    ----------
    client : BaseChatClient
        Automatically injected via Provide["client"]
    global_tools : dict[str, ToolProtocol]
        Automatically injected via Provide["global_tools"]

    Returns
    -------
    ChatAgent
        Configured venue specialist agent with web search capabilities

    Notes
    -----
    Uses custom web_search @ai_function instead of HostedWebSearchTool for
    better control over response formatting for language models.
    """
    # TODO: Exercise 1 - Create Venue Specialist agent with web search capability
    # Initialize agent-specific tools
    agent_tools: list[ToolProtocol] = [web_search]

    if global_tools.get("sequential-thinking"):
        # Include MCP sequential-thinking tool from global tools
        agent_tools.append(global_tools["sequential-thinking"])

    return client.create_agent(
        name="venue_specialist",
        description="Expert in venue selection, site visits, and facility management for events.",
        instructions=venue_specialist.SYSTEM_PROMPT,
        tools=agent_tools,
        response_format=SpecialistOutput,
        **model_config,
    )

    # Agent Creation - Study Notes

    # Agent Creation Pattern:
    # @inject decorator: Enables automatic dependency injection - the framework provides client, global_tools, and model_config automatically
    # client.create_agent(): Factory method that creates all agents
    # name: Identifies the agent in workflow routing (must match IDs in workflow/executors.py)
    # description: Human-readable explanation shown in DevUI
    # instructions: System prompt from prompts/venue_specialist.py defining expertise
    # tools: List of capabilities - starts with web_search, conditionally adds MCP tool
    # response_format: Enforces structured JSON output using SpecialistOutput model
    # **model_config: Spreads configuration including store=True for service-managed threads

    #Key Architecture Decisions:
    # Dependency Injection: No manual argument passing - dependencies "injected" by container.py. Cleaner code, better testability.
    # Service-Managed Threads: Azure maintains conversation history automatically via store=True (in model_config). You don't track messages manually.
    # Dynamic Tool Loading: Code checks if MCP tool exists (global_tools.get("sequential-thinking")) before adding. Makes agent work in different environments.
    # Structured Output: SpecialistOutput ensures predictable JSON with summary, next_agent, user_input_needed fields for reliable workflow routing.

    # Understanding Agent Tools
    # Your venue specialist starts with one required tool:
    # web_search: Custom @ai_function for Bing-powered web search (Exercise 2)
    # Then conditionally adds an optional tool:
    # sequential-thinking: MCP tool for advanced reasoning (if available)
    # This pattern (required tool + optional enhancement) is used across all specialist agents in the workflow.