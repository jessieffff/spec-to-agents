# Copyright (c) Microsoft. All rights reserved.

"""Custom message types for workflow human-in-the-loop interactions."""

from dataclasses import dataclass, field
from typing import Any

from agent_framework import ChatMessage
from pydantic import BaseModel, Field
from typing_extensions import Literal


@dataclass
class HumanFeedbackRequest:
    """
    Request for human input during event planning workflow.

    This dataclass is used with ctx.request_info() to pause the workflow
    and request clarification, selection, or approval from the user.

    Attributes
    ----------
    prompt : str
        Clear question or instruction for the user
    context : dict[str, Any]
        Supporting information such as options, data, constraints
    request_type : str
        Category of request (e.g., "clarification", "selection", "approval")
    requesting_agent : str
        ID of the specialist agent that requested this input
    conversation : list[ChatMessage]
        Full conversation history up to this point, used to restore context
        when routing back to the requesting agent after human feedback

    Examples
    --------
    >>> HumanFeedbackRequest(
    ...     prompt="Which venue do you prefer?",
    ...     context={"venues": [{"name": "Venue A", "capacity": 50}]},
    ...     request_type="selection",
    ...     requesting_agent="venue",
    ...     conversation=[ChatMessage(Role.USER, text="Plan a party")],
    ... )
    """

    prompt: str
    context: dict[str, Any]
    request_type: str
    requesting_agent: str
    conversation: list[ChatMessage] = field(default_factory=list)  # type: ignore


class SpecialistOutput(BaseModel):
    """
    Structured output from each specialist agent.

    This model enforces that specialists provide:
    1. A concise summary of their work
    2. Routing decision (next_agent or user_input_needed)
    3. Optional user prompt if input is needed

    Examples
    --------
    Route to next agent:
    >>> SpecialistOutput(summary="Researched 3 venues: A ($2k), B ($3k), C ($4k)", next_agent="budget")

    Request user input:
    >>> SpecialistOutput(
    ...     summary="Found 3 venue options",
    ...     next_agent=None,
    ...     user_input_needed=True,
    ...     user_prompt="Which venue do you prefer: A, B, or C?",
    ... )
    """

    # TODO: Exercise 4 - Define structured output fields for agent responses
    
    #Exercise 4 - Define structured output fields for agent responses

    summary: str = Field(description="Concise summary of this specialist's recommendations (max 200 words)")
    next_agent: Literal["venue", "budget", "catering", "logistics"] | None = Field(
        description=(
            "ID of next agent to route to ('venue', 'budget', 'catering', 'logistics'), or None if done/need user input, requests to other sub-agents from a sub-agent should always go through the coordinator (e.g. venue → event_coordinator → budget)"
        )
    )
    user_input_needed: bool = Field(default=False, description="Whether user input is required before proceeding")
    user_prompt: str | None = Field(default=None, description="Question to ask user if user_input_needed=True")

__all__ = ["HumanFeedbackRequest", "SpecialistOutput"]

# Structured Output Format Study Notes
# Structured Outputs with Pydantic:

# BaseModel: Pydantic base class providing type validation, serialization, and schema generation
# Field(description=...): Provides semantic hints to the LLM about each field's purpose and valid values
# Type hints with validation:
# Literal["venue", "budget", "catering", "logistics"]: Restricts next_agent to only valid agent IDs
# str | None: Means "string or null" - LLM understands optional fields
# bool: Boolean field for yes/no decisions
# Default values: default=False provides fallback if field is omitted in LLM response

# Why Structured Outputs Matter:
# Before structured outputs (free-form text):
# # Agent returns: "I think we should check with the budget analyst next, 
# # but first let me ask the user which venue they prefer..."
# # Your code needs fragile parsing:
# if "budget" in response.lower():
#     next_agent = "budget"
# if "ask" in response or "user" in response:
#     user_input_needed = True
# # Breaks easily! What if text mentions "budget" in a different context?
# With structured outputs (Pydantic model):
# Agent MUST return valid JSON:
# {
#   "summary": "Found 3 venues...",
#   "next_agent": "budget",
#   "user_input_needed": false,
#   "user_prompt": null
# }

# # Your code is simple and reliable:
# if output.user_input_needed:
#     await ctx.request_info(...)
# elif output.next_agent:
#     await ctx.send_message(..., target_id=output.next_agent)
# else:
#     await synthesize_final_plan()

# Using Literal for Type Safety: The Literal["venue", "budget", "catering", "logistics"] type means:
# Validation: Only these exact strings are valid - typos like "budjet" cause errors
# LLM guidance: The LLM sees the allowed values in the schema and won't hallucinate invalid IDs
# IDE autocomplete: Your code editor suggests valid values when accessing output.next_agent

#workflow
# In agent creation (agents/venue_specialist.py):
# agent = client.create_agent(
#     name="venue_specialist",
#     response_format=SpecialistOutput,  # Forces structured output
#     ...
# )

# # Agent's response is automatically validated:
# response = await agent.run(user_message)
# output = response.value  # Already parsed as SpecialistOutput!

# # Coordinator uses fields for routing (workflow/executors.py):
# if output.user_input_needed:
#     # Pause for human input
# elif output.next_agent:
#     # Route to specified agent
# else:
#     # Workflow complete

#Example Responses:
#Autonomous routing (agent proceeds to next specialist):
# {
#   "summary": "Researched 3 venues: The Foundry ($2k, 60 capacity, modern downtown), Pioneer Square Hall ($1.5k, 50 capacity, historic), Fremont Studios ($3k, 80 capacity, industrial). Recommended The Foundry for best balance of location, capacity, and budget.",
#   "next_agent": "budget",
#   "user_input_needed": false,
#   "user_prompt": null
# }

#Request user input (agent needs clarification):
# {
#   "summary": "Found 3 excellent venue options with different tradeoffs in price, location, and ambiance. Each meets your capacity requirement of 50 people.",
#   "next_agent": null,
#   "user_input_needed": true,
#   "user_prompt": "Which venue style appeals to you: The Foundry (modern, $2k), Pioneer Square Hall (historic, $1.5k), or Fremont Studios (industrial, $3k)?"
# }

#Workflow complete (final specialist finished):
# {
#   "summary": "Created comprehensive event timeline: setup 2-5pm, doors 6pm, reception 6:30pm, dinner 7pm, program 8pm, close 10pm. Weather forecast clear, all vendor coordination confirmed, calendar events created.",
#   "next_agent": null,
#   "user_input_needed": false,
#   "user_prompt": null
# }

#Understanding the Routing Logic
# specialist_output = parse_specialist_output(response)

# if specialist_output.user_input_needed:
#     # Pause workflow and request human input via DevUI
#     await ctx.request_info(...)

# elif specialist_output.next_agent:
#     # Route to specified specialist
#     await ctx.send_message(..., target_id=specialist_output.next_agent)

# else:
#     # Both fields are None/False → workflow complete
#     await synthesize_final_plan()
