"""
Jira A2A Agent Server
A2A Protocol compliant server for Jira operations
Integrates with ServiceNow AI Agent Studio
"""

import os
import logging
import uvicorn
from dotenv import load_dotenv
from a2a.server.apps import A2AStarletteApplication
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import (
    AgentCard,
    AgentSkill,
    AgentCapabilities,
)
from jira_a2a_executor import JiraA2AExecutor

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Server configuration
SERVER_HOST = os.getenv("SERVER_HOST", "0.0.0.0")
SERVER_PORT = int(os.getenv("SERVER_PORT", "8080"))
PUBLIC_URL = os.getenv("PUBLIC_URL", f"http://{SERVER_HOST}:{SERVER_PORT}").rstrip("/")


def build_agent_card() -> AgentCard:
    """
    Build the A2A Agent Card defining capabilities and skills
    
    Returns:
        Configured AgentCard
    """
    
    skill_definitions = [
        AgentSkill(
            id="project_listing",
            name="List Jira Projects",
            description="Retrieve all Jira projects accessible to the user",
            tags=["jira", "projects", "list", "view"],
            examples=[
                "Show me all Jira projects",
                "List available projects",
                "What projects can I access?"
            ]
        ),
        AgentSkill(
            id="issue_search",
            name="Search Issues",
            description="Search Jira issues using JQL queries or natural language",
            tags=["jira", "issues", "search", "query", "jql"],
            examples=[
                "Find all bugs in project DEMO",
                "Show issues assigned to me",
                "Search for high priority tasks",
                "List issues created this week in project TEST"
            ]
        ),
        AgentSkill(
            id="issue_creation",
            name="Create Issue",
            description="Create new issues in Jira projects with customizable fields",
            tags=["jira", "issues", "create", "new"],
            examples=[
                "Create a bug: Login form validation error in project DEMO",
                "Create task for API documentation",
                "New issue: Implement user authentication feature"
            ]
        ),
        AgentSkill(
            id="issue_details",
            name="Get Issue Details",
            description="Fetch comprehensive information about a specific Jira issue",
            tags=["jira", "issues", "details", "info", "view"],
            examples=[
                "Show details for DEMO-123",
                "Get info about issue TEST-456",
                "What's the status of PROJ-789?"
            ]
        ),
        AgentSkill(
            id="issue_update",
            name="Update Issue",
            description="Modify existing issue fields including summary, description, and priority",
            tags=["jira", "issues", "update", "modify", "edit"],
            examples=[
                "Update DEMO-123 title to 'New bug title'",
                "Change description of TEST-456",
                "Set PROJ-789 priority to High"
            ]
        ),
        AgentSkill(
            id="comment_posting",
            name="Post Comment",
            description="Add comments to Jira issues",
            tags=["jira", "issues", "comment", "note"],
            examples=[
                "Comment on DEMO-123: Fixed in latest deployment",
                "Add note to TEST-456 about progress",
                "Leave comment on PROJ-789"
            ]
        ),
        AgentSkill(
            id="workflow_transition",
            name="Transition Issue Status",
            description="Move issues through workflow states (To Do, In Progress, Done, etc.)",
            tags=["jira", "issues", "workflow", "status", "transition"],
            examples=[
                "Move DEMO-123 to In Progress",
                "Mark TEST-456 as Done",
                "Transition PROJ-789 to Review"
            ]
        ),
        AgentSkill(
            id="issue_assignment",
            name="Assign Issue",
            description="Assign or unassign issues to users",
            tags=["jira", "issues", "assign", "assignee", "user"],
            examples=[
                "Assign DEMO-123 to john.doe@company.com",
                "Assign this to me",
                "Unassign TEST-456"
            ]
        ),
    ]
    
    return AgentCard(
        name="Jira A2A Agent",
        description="Intelligent Jira assistant powered by AI. Manages projects, issues, workflows, "
                    "and collaboration through natural language. Supports JQL queries, issue lifecycle "
                    "management, and workflow automation.",
        url=PUBLIC_URL,
        version="1.0.0",
        capabilities=AgentCapabilities(
            streaming=True,
            pushNotifications=False,
            stateTransitionHistory=False,
        ),
        skills=skill_definitions,
        defaultInputModes=["text"],
        defaultOutputModes=["text"],
    )


def initialize_application():
    """
    Initialize and configure the A2A application
    
    Returns:
        Configured Starlette application
    """
    
    # Create agent executor
    executor = JiraA2AExecutor()
    
    # Create request handler with task store
    handler = DefaultRequestHandler(
        agent_executor=executor,
        task_store=InMemoryTaskStore(),
    )
    
    # Build agent card
    card = build_agent_card()
    
    # Create A2A application
    a2a_application = A2AStarletteApplication(
        agent_card=card,
        http_handler=handler,
    )
    
    logger.info("A2A application initialized successfully")
    
    # Return Starlette app
    return a2a_application.build()


# Create app instance
app = initialize_application()


if __name__ == "__main__":
    logger.info("=" * 60)
    logger.info("Starting Jira A2A Agent Server")
    logger.info("=" * 60)
    logger.info(f"Host: {SERVER_HOST}")
    logger.info(f"Port: {SERVER_PORT}")
    logger.info(f"Agent Card: {PUBLIC_URL}/.well-known/agent.json")
    logger.info(f"Health Check: {PUBLIC_URL}/health")
    logger.info("=" * 60)
    
    uvicorn.run(
        "server:app",
        host=SERVER_HOST,
        port=SERVER_PORT,
        reload=False,
        log_level="info"
    )
