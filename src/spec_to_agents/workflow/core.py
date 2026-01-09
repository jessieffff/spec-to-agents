# Copyright (c) Microsoft. All rights reserved.

"""Event planning multi-agent workflow definition and lazy initialization."""

from agent_framework import (
    AgentExecutor,
    BaseChatClient,
    Workflow,
    WorkflowBuilder,
)
from dependency_injector.wiring import Provide, inject

from spec_to_agents.agents import (
    budget_analyst,
    catering_coordinator,
    event_coordinator,
    logistics_manager,
    venue_specialist,
)
from spec_to_agents.workflow.executors import EventPlanningCoordinator


@inject
def build_event_planning_workflow(
    client: BaseChatClient = Provide["client"],
) -> Workflow:
    """
    Build the multi-agent event planning workflow with human-in-the-loop capabilities.

    Architecture
    ------------
    Uses coordinator-centric star topology with 5 executors:
    - EventPlanningCoordinator: Manages routing and human-in-the-loop using service-managed threads
    - VenueSpecialist: Venue research via custom web_search tool
    - BudgetAnalyst: Financial planning via Code Interpreter
    - CateringCoordinator: Food planning via custom web_search tool
    - LogisticsManager: Scheduling, weather, calendar management

    Conversation history is managed automatically by service-managed threads (store=True).
    No manual message tracking or summarization overhead.

    Workflow Pattern
    ----------------
    Star topology with bidirectional edges:
    - Coordinator ←→ Venue Specialist
    - Coordinator ←→ Budget Analyst
    - Coordinator ←→ Catering Coordinator
    - Coordinator ←→ Logistics Manager

    Human-in-the-Loop
    ------------------
    Specialists can call request_user_input tool when they need clarification,
    selection, or approval. The coordinator intercepts these tool calls and uses
    ctx.request_info() + @response_handler to pause the workflow, emit
    RequestInfoEvent, and resume with user responses via DevUI.

    Parameters
    ----------
    client : AzureAIAgentClient
        Azure AI agent client for creating workflow agents.
        Should be managed via async context manager in calling code for automatic cleanup.
    mcp_tool : MCPStdioTool | None, optional
        Connected MCP tool for coordinator's sequential thinking capabilities.
        If None, coordinator operates without MCP tool assistance.
        Must be connected (within async context manager) before passing to workflow.

    Returns
    -------
    Workflow
        Configured workflow instance ready for execution via DevUI
        or programmatic invocation.

    Notes
    -----
    The workflow uses sequential orchestration managed by the coordinator.
    Human-in-the-loop is optional: the workflow can complete autonomously
    if agents have sufficient context and choose not to request user input.

    Requires Microsoft Foundry credentials configured via environment variables
    or Azure CLI authentication.

    The client parameter should be managed as an async context manager in the
    calling code to ensure proper cleanup of agents when the workflow is done.
    """
    # TODO: Exercise 5 - Build the event planning workflow with agent executors
    # Exercise 5 - Build the event planning workflow with agent executors

    # Create agents
    coordinator_agent = event_coordinator.create_agent()
    venue_agent = venue_specialist.create_agent()
    budget_agent = budget_analyst.create_agent()
    catering_agent = catering_coordinator.create_agent()
    logistics_agent = logistics_manager.create_agent()

    # Create coordinator executor with routing logic
    coordinator = EventPlanningCoordinator(coordinator_agent)

    # Create specialist executors
    venue_exec = AgentExecutor(agent=venue_agent, id="venue")
    budget_exec = AgentExecutor(agent=budget_agent, id="budget")
    catering_exec = AgentExecutor(agent=catering_agent, id="catering")
    logistics_exec = AgentExecutor(agent=logistics_agent, id="logistics")

    # Build workflow with bidirectional star topology
    workflow = (
        WorkflowBuilder(
            name="Event Planning Workflow",
            description=(
                "Multi-agent event planning workflow with venue selection, budgeting, "
                "catering, and logistics coordination. Supports human-in-the-loop for "
                "clarification and approval."
            ),
            max_iterations=30,  # Prevent infinite loops
        )
        # Set coordinator as start executor
        .set_start_executor(coordinator)
        # Bidirectional edges: Coordinator ←→ Each Specialist
        .add_edge(coordinator, venue_exec)
        .add_edge(venue_exec, coordinator)
        .add_edge(coordinator, budget_exec)
        .add_edge(budget_exec, coordinator)
        .add_edge(coordinator, catering_exec)
        .add_edge(catering_exec, coordinator)
        .add_edge(coordinator, logistics_exec)
        .add_edge(logistics_exec, coordinator)
        .build()
    )

    # Set stable ID to prevent URL issues on restart
    workflow.id = "event-planning-workflow"
    return workflow

    # Workdflow Study Notes
    # Workflow Builder Pattern:
    # WorkflowBuilder: Fluent API for constructing workflows with method chaining
    # .set_start_executor(): Defines workflow entry point (receives initial user message)
    # .add_edge(from_executor, to_executor): Adds directed communication path between executors
    # .build(): Validates graph structure and creates immutable workflow instance
    # max_iterations: Safety limit prevents infinite loops in cyclic workflows

    # Dependency Injection in Action: Notice how agent creation is simple:
    # coordinator_agent = event_coordinator.create_agent()  # No arguments!
    # venue_agent = venue_specialist.create_agent()         # DI provides dependencies
    # The @inject decorator on build_event_planning_workflow and on each create_agent() function enables 
    # automatic parameter injection. The DI container (from container.py) provides:
    # client: Azure AI agent client
    # global_tools: MCP tools dictionary
    # model_config: Agent configuration

    # Executor Types:
    # EventPlanningCoordinator: Custom executor (extends Executor class) with:
    # @handler methods for routing logic
    # @response_handler for human-in-the-loop
    # Access to WorkflowContext for ctx.send_message() and ctx.request_info()

    # AgentExecutor: Standard wrapper for ChatAgent instances
    # Simple pass-through: receives message → runs agent → returns response
    # id parameter crucial for routing: SpecialistOutput.next_agent="budget" routes to executor with id="budget"

    # Star Topology Architecture:
    #     Linear (rigid):
    #     Venue → Budget → Catering → Logistics
    #     (agents execute in fixed order)

    # Star (flexible):
    #              Venue
    #                ↑↓
    #     Budget ← Coordinator → Catering
    #                ↑↓
    #             Logistics
    #     (coordinator routes dynamically based on SpecialistOutput.next_agent)
    #     Why Bidirectional Edges? Each specialist needs two edges:

    # Coordinator → Specialist: Send work requests
    # Specialist → Coordinator: Return SpecialistOutput for routing decisions
    # Without bidirectional edges, specialists couldn't report back to the coordinator!

    # Workflow Execution Flow:
    # User starts workflow
    # result = await workflow.run("Plan a corporate party for 50 people")

    # # Execution trace:
    # 1. User message → Coordinator (start_executor)
    # 2. Coordinator reads request → routes to venue specialist
    #    await ctx.send_message(..., target_id="venue")

    # 3. Venue specialist searches venues → returns:
    #    SpecialistOutput(
    #        summary="Found 3 venues...",
    #        next_agent="budget",
    #        user_input_needed=False
    #    )

    # 4. Coordinator receives response → routes to budget:
    #    await ctx.send_message(..., target_id="budget")

    # 5. Budget analyst allocates costs → returns:
    #    SpecialistOutput(next_agent="catering", ...)

    # 6. Coordinator routes to catering → then logistics → then synthesizes final plan

    # 7. Coordinator yields final output:
    #    await ctx.yield_output(final_plan)
