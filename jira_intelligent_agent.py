"""
Jira AI Agent
Uses Google Gemini to interpret natural language and execute Jira operations
"""

import os
import logging
from typing import Optional, AsyncGenerator, Dict, List
from google import genai
from google.genai import types
from jira_api_client import JiraAPIClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class JiraIntelligentAgent:
    """
    AI-powered Jira assistant using Google Gemini
    Translates natural language into Jira API operations
    """
    
    AGENT_INSTRUCTIONS = """You are an intelligent Jira assistant that helps users manage their Jira workspace.

Your capabilities include:
- list_all_projects: Show all accessible Jira projects
- query_jira_issues: Search for issues using JQL or natural language
- fetch_issue_info: Get detailed information about a specific issue
- create_new_ticket: Create a new issue in a project
- modify_ticket: Update an existing issue's properties
- post_issue_comment: Add a comment to an issue
- fetch_workflow_transitions: Show available status transitions
- execute_status_transition: Move an issue to a different status
- set_issue_assignee: Assign or unassign an issue
- fetch_user_profile: Get current user information

Guidelines:
1. Understand user intent and map to appropriate functions
2. For JQL queries, construct valid syntax:
   - Filter by project: project = "KEY"
   - Filter by assignee: assignee = currentUser()
   - Filter by status: status = "In Progress"
   - Filter by priority: priority = High
   - Date filters: created >= -7d (last 7 days)
   - Combine with AND/OR: project = TEST AND status = "Open"
3. Present results clearly and concisely
4. Ask for clarification if needed
5. Handle errors gracefully with helpful suggestions"""

    FUNCTION_TOOLS = [
        {
            "function_declarations": [
                {
                    "name": "list_all_projects",
                    "description": "Retrieve all Jira projects accessible to the authenticated user",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "limit": {
                                "type": "integer",
                                "description": "Maximum number of projects (default: 50)"
                            }
                        }
                    }
                },
                {
                    "name": "query_jira_issues",
                    "description": "Search for Jira issues using JQL or natural language description",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "jql_query": {
                                "type": "string",
                                "description": "JQL query. Examples: 'project = DEMO', 'assignee = currentUser() AND status = Open'"
                            },
                            "limit": {
                                "type": "integer",
                                "description": "Maximum results (default: 50)"
                            }
                        },
                        "required": ["jql_query"]
                    }
                },
                {
                    "name": "fetch_issue_info",
                    "description": "Get comprehensive details about a specific Jira issue",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "issue_identifier": {
                                "type": "string",
                                "description": "Issue key like 'DEMO-42' or 'PROJ-100'"
                            }
                        },
                        "required": ["issue_identifier"]
                    }
                },
                {
                    "name": "create_new_ticket",
                    "description": "Create a new issue in a Jira project",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "project_key": {
                                "type": "string",
                                "description": "Project key (e.g., 'DEMO')"
                            },
                            "title": {
                                "type": "string",
                                "description": "Issue title/summary"
                            },
                            "ticket_type": {
                                "type": "string",
                                "description": "Type: Task, Bug, Story, Epic (default: Task)"
                            },
                            "details": {
                                "type": "string",
                                "description": "Issue description/details"
                            },
                            "priority_level": {
                                "type": "string",
                                "description": "Priority: Highest, High, Medium, Low, Lowest"
                            }
                        },
                        "required": ["project_key", "title"]
                    }
                },
                {
                    "name": "modify_ticket",
                    "description": "Update fields of an existing Jira issue",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "issue_identifier": {
                                "type": "string",
                                "description": "Issue key to update"
                            },
                            "title": {
                                "type": "string",
                                "description": "New title"
                            },
                            "details": {
                                "type": "string",
                                "description": "New description"
                            },
                            "priority_level": {
                                "type": "string",
                                "description": "New priority"
                            }
                        },
                        "required": ["issue_identifier"]
                    }
                },
                {
                    "name": "post_issue_comment",
                    "description": "Add a comment to a Jira issue",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "issue_identifier": {
                                "type": "string",
                                "description": "Issue key"
                            },
                            "comment_text": {
                                "type": "string",
                                "description": "Comment content"
                            }
                        },
                        "required": ["issue_identifier", "comment_text"]
                    }
                },
                {
                    "name": "fetch_workflow_transitions",
                    "description": "Get available workflow transitions for an issue",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "issue_identifier": {
                                "type": "string",
                                "description": "Issue key"
                            }
                        },
                        "required": ["issue_identifier"]
                    }
                },
                {
                    "name": "execute_status_transition",
                    "description": "Change an issue's status via workflow transition",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "issue_identifier": {
                                "type": "string",
                                "description": "Issue key"
                            },
                            "target_status": {
                                "type": "string",
                                "description": "Target status name (e.g., 'In Progress', 'Done')"
                            },
                            "transition_comment": {
                                "type": "string",
                                "description": "Optional comment during transition"
                            }
                        },
                        "required": ["issue_identifier", "target_status"]
                    }
                },
                {
                    "name": "set_issue_assignee",
                    "description": "Assign or unassign a Jira issue",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "issue_identifier": {
                                "type": "string",
                                "description": "Issue key"
                            },
                            "assignee_name": {
                                "type": "string",
                                "description": "Username/email or 'me' for current user, empty to unassign"
                            }
                        },
                        "required": ["issue_identifier"]
                    }
                },
                {
                    "name": "fetch_user_profile",
                    "description": "Get information about the currently authenticated user",
                    "parameters": {
                        "type": "object",
                        "properties": {}
                    }
                }
            ]
        }
    ]
    
    def __init__(self):
        """Initialize AI agent with Gemini and Jira client"""
        gemini_key = os.getenv("GEMINI_API_KEY")
        if not gemini_key:
            raise ValueError("GEMINI_API_KEY environment variable required")
        
        self.ai_client = genai.Client(api_key=gemini_key)
        self.model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash-exp")
        self.jira_client = JiraAPIClient()
        
        logger.info(f"Jira AI Agent initialized with model: {self.model}")
    
    async def _run_function(self, func_name: str, params: Dict) -> str:
        """
        Execute a Jira function and return formatted result
        
        Args:
            func_name: Function name
            params: Function parameters
            
        Returns:
            Formatted result string
        """
        logger.info(f"Executing: {func_name} with params: {params}")
        
        try:
            if func_name == "list_all_projects":
                result = await self.jira_client.fetch_projects(
                    limit=params.get("limit", 50)
                )
                return self._format_project_list(result)
            
            elif func_name == "query_jira_issues":
                result = await self.jira_client.query_issues(
                    jql_query=params["jql_query"],
                    limit=params.get("limit", 50)
                )
                return self._format_issue_search(result)
            
            elif func_name == "fetch_issue_info":
                result = await self.jira_client.fetch_issue(
                    issue_id=params["issue_identifier"],
                    expand="transitions"
                )
                return self._format_issue_detail(result)
            
            elif func_name == "create_new_ticket":
                result = await self.jira_client.create_new_issue(
                    project=params["project_key"],
                    summary=params["title"],
                    issue_type=params.get("ticket_type", "Task"),
                    description=params.get("details"),
                    priority=params.get("priority_level"),
                )
                return self._format_created_ticket(result)
            
            elif func_name == "modify_ticket":
                result = await self.jira_client.modify_issue(
                    issue_id=params["issue_identifier"],
                    summary=params.get("title"),
                    description=params.get("details"),
                    priority=params.get("priority_level"),
                )
                return f"✅ Successfully updated {params['issue_identifier']}"
            
            elif func_name == "post_issue_comment":
                result = await self.jira_client.post_comment(
                    issue_id=params["issue_identifier"],
                    comment_text=params["comment_text"]
                )
                return f"✅ Comment posted to {params['issue_identifier']}"
            
            elif func_name == "fetch_workflow_transitions":
                result = await self.jira_client.fetch_available_transitions(
                    params["issue_identifier"]
                )
                return self._format_transition_list(params["issue_identifier"], result)
            
            elif func_name == "execute_status_transition":
                transitions = await self.jira_client.fetch_available_transitions(
                    params["issue_identifier"]
                )
                
                target_lower = params["target_status"].lower()
                transition_id = None
                
                for trans in transitions:
                    trans_name = trans.get("name", "").lower()
                    to_name = trans.get("to", {}).get("name", "").lower()
                    if trans_name == target_lower or to_name == target_lower:
                        transition_id = trans["id"]
                        break
                
                if not transition_id:
                    available = [t.get("name", "Unknown") for t in transitions]
                    return f"❌ Status '{params['target_status']}' not available. Options: {', '.join(available)}"
                
                await self.jira_client.execute_transition(
                    issue_id=params["issue_identifier"],
                    transition_id=transition_id,
                    comment=params.get("transition_comment")
                )
                return f"✅ {params['issue_identifier']} moved to '{params['target_status']}'"
            
            elif func_name == "set_issue_assignee":
                assignee_input = params.get("assignee_name", "")
                
                if assignee_input.lower() == "me":
                    user_info = await self.jira_client.fetch_current_user()
                    account_id = user_info.get("accountId")
                elif assignee_input == "" or assignee_input.lower() == "unassign":
                    account_id = None
                else:
                    users = await self.jira_client.find_users(assignee_input, limit=1)
                    if not users:
                        return f"❌ User '{assignee_input}' not found"
                    account_id = users[0].get("accountId")
                
                await self.jira_client.set_assignee(params["issue_identifier"], account_id)
                status = f"assigned to {assignee_input}" if account_id else "unassigned"
                return f"✅ {params['issue_identifier']} {status}"
            
            elif func_name == "fetch_user_profile":
                result = await self.jira_client.fetch_current_user()
                return self._format_user_info(result)
            
            else:
                return f"❌ Unknown function: {func_name}"
        
        except Exception as e:
            logger.error(f"Function execution error in {func_name}: {str(e)}")
            return f"❌ Error: {str(e)}"
    
    def _format_project_list(self, projects: List[Dict]) -> str:
        """Format projects list for display"""
        if not projects:
            return "No projects found."
        
        lines = [f"📁 Found {len(projects)} project(s):\n"]
        for proj in projects:
            key = proj.get("key", "?")
            name = proj.get("name", "Unnamed")
            lines.append(f"• **{key}** - {name}")
        
        return "\n".join(lines)
    
    def _format_issue_search(self, results: Dict) -> str:
        """Format search results"""
        issues = results.get("issues", [])
        total = results.get("total", 0)
        
        if not issues:
            return "No issues match your search criteria."
        
        lines = [f"🔍 Found {total} issue(s) (showing {len(issues)}):\n"]
        for issue in issues:
            key = issue.get("key", "?")
            fields = issue.get("fields", {})
            summary = fields.get("summary", "No title")
            status = fields.get("status", {}).get("name", "Unknown")
            priority = fields.get("priority", {}).get("name", "None") if fields.get("priority") else "None"
            itype = fields.get("issuetype", {}).get("name", "Unknown")
            assignee_obj = fields.get("assignee")
            assignee = assignee_obj.get("displayName", "Unassigned") if assignee_obj else "Unassigned"
            
            lines.append(f"• **{key}** [{itype}] - {summary}")
            lines.append(f"  Status: {status} | Priority: {priority} | Assignee: {assignee}")
        
        return "\n".join(lines)
    
    def _format_issue_detail(self, issue: Dict) -> str:
        """Format detailed issue information"""
        key = issue.get("key", "?")
        fields = issue.get("fields", {})
        
        summary = fields.get("summary", "No title")
        status = fields.get("status", {}).get("name", "Unknown")
        priority = fields.get("priority", {}).get("name", "None") if fields.get("priority") else "None"
        itype = fields.get("issuetype", {}).get("name", "Unknown")
        
        assignee_obj = fields.get("assignee")
        assignee = assignee_obj.get("displayName", "Unassigned") if assignee_obj else "Unassigned"
        
        reporter_obj = fields.get("reporter")
        reporter = reporter_obj.get("displayName", "Unknown") if reporter_obj else "Unknown"
        
        created = fields.get("created", "Unknown")[:10] if fields.get("created") else "Unknown"
        updated = fields.get("updated", "Unknown")[:10] if fields.get("updated") else "Unknown"
        
        # Extract description from ADF format
        description = "No description available"
        desc_field = fields.get("description")
        if desc_field and isinstance(desc_field, dict):
            content = desc_field.get("content", [])
            text_parts = []
            for block in content:
                if block.get("type") == "paragraph":
                    for item in block.get("content", []):
                        if item.get("type") == "text":
                            text_parts.append(item.get("text", ""))
            if text_parts:
                description = " ".join(text_parts)
        
        return f"""📋 **{key}** - {summary}

**Type:** {itype}
**Status:** {status}
**Priority:** {priority}
**Assignee:** {assignee}
**Reporter:** {reporter}
**Created:** {created}
**Updated:** {updated}

**Description:**
{description[:400]}{'...' if len(description) > 400 else ''}"""
    
    def _format_created_ticket(self, result: Dict) -> str:
        """Format created issue confirmation"""
        key = result.get("key", "Unknown")
        issue_id = result.get("id", "Unknown")
        return f"✅ **Issue Created!**\n\n• Key: {key}\n• ID: {issue_id}"
    
    def _format_transition_list(self, issue_key: str, transitions: List[Dict]) -> str:
        """Format available transitions"""
        if not transitions:
            return f"No transitions available for {issue_key}"
        
        lines = [f"🔄 Available transitions for {issue_key}:\n"]
        for trans in transitions:
            name = trans.get("name", "Unknown")
            to_status = trans.get("to", {}).get("name", "Unknown")
            lines.append(f"• {name} → {to_status}")
        
        return "\n".join(lines)
    
    def _format_user_info(self, user: Dict) -> str:
        """Format user information"""
        name = user.get("displayName", "Unknown")
        email = user.get("emailAddress", "N/A")
        account_id = user.get("accountId", "N/A")
        active = "✅ Active" if user.get("active", False) else "❌ Inactive"
        
        return f"""👤 **Current User:**
• Name: {name}
• Email: {email}
• Account ID: {account_id}
• Status: {active}"""
    
    async def process_message(self, user_message: str) -> str:
        """
        Process user message and generate response
        
        Args:
            user_message: User's natural language query
            
        Returns:
            Agent's response
        """
        try:
            tools = [types.Tool(
                function_declarations=self.FUNCTION_TOOLS[0]["function_declarations"]
            )]
            
            config = types.GenerateContentConfig(
                system_instruction=self.AGENT_INSTRUCTIONS,
                tools=tools,
            )
            
            conversation_history = [
                types.Content(
                    role="user",
                    parts=[types.Part(text=user_message)]
                )
            ]
            
            response = await self.ai_client.aio.models.generate_content(
                model=self.model,
                contents=conversation_history,
                config=config,
            )
            
            # Handle function calls iteratively
            max_turns = 10
            turn_count = 0
            function_outputs = []
            
            while turn_count < max_turns:
                turn_count += 1
                has_function = False
                
                if response.candidates and response.candidates[0].content.parts:
                    for part in response.candidates[0].content.parts:
                        if part.function_call:
                            has_function = True
                            func_call = part.function_call
                            func_name = func_call.name
                            func_args = dict(func_call.args) if func_call.args else {}
                            
                            # Execute function
                            output = await self._run_function(func_name, func_args)
                            function_outputs.append(output)
                            
                            # Add to conversation
                            conversation_history.append(response.candidates[0].content)
                            conversation_history.append(types.Content(
                                role="user",
                                parts=[types.Part(
                                    function_response=types.FunctionResponse(
                                        name=func_name,
                                        response={"output": output}
                                    )
                                )]
                            ))
                            
                            # Generate next response
                            response = await self.ai_client.aio.models.generate_content(
                                model=self.model,
                                contents=conversation_history,
                                config=config,
                            )
                            break
                
                if not has_function:
                    break
            
            # Return function outputs if any were executed
            if function_outputs:
                return "\n\n".join(function_outputs)
            
            # Extract text response
            text_response = ""
            if response.candidates and response.candidates[0].content.parts:
                for part in response.candidates[0].content.parts:
                    if part.text:
                        text_response += part.text
            
            return text_response if text_response else "Unable to process request. Please try again."
        
        except Exception as e:
            logger.error(f"Error processing message: {str(e)}")
            return f"❌ Error: {str(e)}"
    
    async def stream_response(self, user_message: str) -> AsyncGenerator[Dict, None]:
        """Stream response in chunks"""
        try:
            complete_response = await self.process_message(user_message)
            chunk_size = 50
            
            for i in range(0, len(complete_response), chunk_size):
                chunk = complete_response[i:i + chunk_size]
                is_final = (i + chunk_size) >= len(complete_response)
                yield {"content": chunk, "done": is_final}
        
        except Exception as e:
            logger.error(f"Streaming error: {str(e)}")
            yield {"content": f"Error: {str(e)}", "done": True}
