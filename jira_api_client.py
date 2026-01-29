"""
Jira API Client
Async client for Jira Cloud REST API v3 operations
"""

import os
import base64
import logging
from typing import Optional, Dict, List, Any
import httpx
from dataclasses import dataclass

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class JiraCredentials:
    """Container for Jira authentication credentials"""
    domain: str
    email: str
    api_token: str
    
    def __post_init__(self):
        """Validate credentials on initialization"""
        if not self.domain.startswith(("http://", "https://")):
            raise ValueError(f"Domain must include protocol (http:// or https://): {self.domain}")
        self.domain = self.domain.rstrip("/")
    
    @property
    def auth_string(self) -> str:
        """Generate base64 encoded auth string"""
        auth = f"{self.email}:{self.api_token}"
        return base64.b64encode(auth.encode()).decode()
    
    @classmethod
    def from_env(cls) -> "JiraCredentials":
        """Load credentials from environment variables"""
        domain = os.getenv("JIRA_DOMAIN")
        email = os.getenv("JIRA_USER_EMAIL")
        token = os.getenv("JIRA_TOKEN")
        
        if not all([domain, email, token]):
            raise ValueError(
                "Missing Jira credentials. Set JIRA_DOMAIN, JIRA_USER_EMAIL, and JIRA_TOKEN"
            )
        
        return cls(domain=domain, email=email, api_token=token)


class JiraAPIClient:
    """
    Async Jira Cloud API Client
    Supports common Jira operations via REST API v3
    """
    
    API_VERSION = "3"
    
    def __init__(self, credentials: Optional[JiraCredentials] = None):
        """
        Initialize Jira API client
        
        Args:
            credentials: JiraCredentials object, loads from env if None
        """
        self.creds = credentials or JiraCredentials.from_env()
        self.base_api_url = f"{self.creds.domain}/rest/api/{self.API_VERSION}"
        logger.info(f"Jira client initialized for: {self.creds.domain}")
    
    def _build_headers(self) -> Dict[str, str]:
        """Build request headers with authentication"""
        return {
            "Authorization": f"Basic {self.creds.auth_string}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
    
    async def _request(
        self,
        method: str,
        endpoint: str,
        json_data: Optional[Dict] = None,
        query_params: Optional[Dict] = None,
    ) -> Any:
        """
        Execute HTTP request to Jira API
        
        Args:
            method: HTTP method
            endpoint: API endpoint path
            json_data: Request body
            query_params: URL query parameters
            
        Returns:
            Response JSON or success dict
        """
        url = f"{self.base_api_url}/{endpoint.lstrip('/')}"
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                resp = await client.request(
                    method=method,
                    url=url,
                    headers=self._build_headers(),
                    json=json_data,
                    params=query_params,
                )
                
                # Handle 204 No Content
                if resp.status_code == 204:
                    return {"success": True, "status": "completed"}
                
                resp.raise_for_status()
                return resp.json()
                
            except httpx.HTTPStatusError as e:
                error_msg = self._extract_error_message(e.response)
                logger.error(f"Jira API error [{e.response.status_code}]: {error_msg}")
                raise Exception(f"Jira API error ({e.response.status_code}): {error_msg}")
            
            except Exception as e:
                logger.error(f"Request failed: {str(e)}")
                raise
    
    def _extract_error_message(self, response: httpx.Response) -> str:
        """Extract error message from response"""
        try:
            error_body = response.json()
            messages = []
            if "errorMessages" in error_body:
                messages.extend(error_body["errorMessages"])
            if "errors" in error_body:
                messages.append(str(error_body["errors"]))
            return "; ".join(messages) if messages else response.text
        except:
            return response.text
    
    # ==================== Project Methods ====================
    
    async def fetch_projects(self, limit: int = 50) -> List[Dict]:
        """
        Fetch all accessible projects
        
        Args:
            limit: Max projects to return
            
        Returns:
            List of project objects
        """
        params = {"maxResults": limit}
        result = await self._request("GET", "project", query_params=params)
        return result if isinstance(result, list) else result.get("values", [])
    
    async def fetch_project_details(self, project_id: str) -> Dict:
        """
        Get detailed project information
        
        Args:
            project_id: Project key or ID
            
        Returns:
            Project details
        """
        return await self._request("GET", f"project/{project_id}")
    
    # ==================== Issue Methods ====================
    
    async def query_issues(
        self,
        jql_query: str,
        limit: int = 50,
        fields: Optional[List[str]] = None,
    ) -> Dict:
        """
        Search issues using JQL
        
        Args:
            jql_query: JQL query string
            limit: Max results
            fields: Fields to include in response
            
        Returns:
            Search results with issues
        """
        if not fields:
            fields = [
                "summary", "status", "assignee", "priority", 
                "issuetype", "created", "updated", "reporter"
            ]
        
        payload = {
            "jql": jql_query,
            "maxResults": limit,
            "fields": fields,
        }
        
        return await self._request("POST", "search", json_data=payload)
    
    async def fetch_issue(
        self,
        issue_id: str,
        fields: Optional[List[str]] = None,
        expand: Optional[str] = None,
    ) -> Dict:
        """
        Get issue by key or ID
        
        Args:
            issue_id: Issue key (e.g., 'PROJ-123')
            fields: Specific fields to return
            expand: Expand options (transitions, changelog, etc.)
            
        Returns:
            Issue details
        """
        params = {}
        if fields:
            params["fields"] = ",".join(fields)
        if expand:
            params["expand"] = expand
        
        return await self._request("GET", f"issue/{issue_id}", query_params=params)
    
    async def create_new_issue(
        self,
        project: str,
        summary: str,
        issue_type: str = "Task",
        description: Optional[str] = None,
        priority: Optional[str] = None,
        assignee_id: Optional[str] = None,
        labels: Optional[List[str]] = None,
    ) -> Dict:
        """
        Create new issue
        
        Args:
            project: Project key
            summary: Issue title
            issue_type: Type (Task, Bug, Story, etc.)
            description: Issue description
            priority: Priority level
            assignee_id: Account ID of assignee
            labels: Issue labels
            
        Returns:
            Created issue info
        """
        fields = {
            "project": {"key": project},
            "summary": summary,
            "issuetype": {"name": issue_type},
        }
        
        if description:
            fields["description"] = self._build_adf_content(description)
        
        if priority:
            fields["priority"] = {"name": priority}
        
        if assignee_id:
            fields["assignee"] = {"accountId": assignee_id}
        
        if labels:
            fields["labels"] = labels
        
        payload = {"fields": fields}
        return await self._request("POST", "issue", json_data=payload)
    
    async def modify_issue(
        self,
        issue_id: str,
        summary: Optional[str] = None,
        description: Optional[str] = None,
        priority: Optional[str] = None,
        labels: Optional[List[str]] = None,
    ) -> Dict:
        """
        Update existing issue
        
        Args:
            issue_id: Issue key
            summary: New summary
            description: New description
            priority: New priority
            labels: New labels
            
        Returns:
            Success response
        """
        fields = {}
        
        if summary:
            fields["summary"] = summary
        
        if description:
            fields["description"] = self._build_adf_content(description)
        
        if priority:
            fields["priority"] = {"name": priority}
        
        if labels is not None:
            fields["labels"] = labels
        
        if not fields:
            return {"success": False, "message": "No fields to update"}
        
        payload = {"fields": fields}
        return await self._request("PUT", f"issue/{issue_id}", json_data=payload)
    
    async def remove_issue(self, issue_id: str) -> Dict:
        """Delete an issue"""
        return await self._request("DELETE", f"issue/{issue_id}")
    
    # ==================== Workflow Methods ====================
    
    async def fetch_available_transitions(self, issue_id: str) -> List[Dict]:
        """
        Get available workflow transitions for issue
        
        Args:
            issue_id: Issue key
            
        Returns:
            List of available transitions
        """
        result = await self._request("GET", f"issue/{issue_id}/transitions")
        return result.get("transitions", [])
    
    async def execute_transition(
        self,
        issue_id: str,
        transition_id: str,
        comment: Optional[str] = None,
    ) -> Dict:
        """
        Execute workflow transition
        
        Args:
            issue_id: Issue key
            transition_id: Transition ID
            comment: Optional comment
            
        Returns:
            Success response
        """
        payload = {"transition": {"id": transition_id}}
        
        if comment:
            payload["update"] = {
                "comment": [
                    {"add": {"body": self._build_adf_content(comment)}}
                ]
            }
        
        return await self._request("POST", f"issue/{issue_id}/transitions", json_data=payload)
    
    # ==================== Comment Methods ====================
    
    async def post_comment(self, issue_id: str, comment_text: str) -> Dict:
        """
        Add comment to issue
        
        Args:
            issue_id: Issue key
            comment_text: Comment content
            
        Returns:
            Created comment
        """
        payload = {"body": self._build_adf_content(comment_text)}
        return await self._request("POST", f"issue/{issue_id}/comment", json_data=payload)
    
    async def fetch_comments(self, issue_id: str, limit: int = 50) -> List[Dict]:
        """
        Get issue comments
        
        Args:
            issue_id: Issue key
            limit: Max comments
            
        Returns:
            List of comments
        """
        params = {"maxResults": limit}
        result = await self._request("GET", f"issue/{issue_id}/comment", query_params=params)
        return result.get("comments", [])
    
    # ==================== User Methods ====================
    
    async def fetch_current_user(self) -> Dict:
        """Get authenticated user info"""
        return await self._request("GET", "myself")
    
    async def find_users(self, search_term: str, limit: int = 50) -> List[Dict]:
        """
        Search for users
        
        Args:
            search_term: Username, email, or display name
            limit: Max results
            
        Returns:
            List of matching users
        """
        params = {"query": search_term, "maxResults": limit}
        return await self._request("GET", "user/search", query_params=params)
    
    async def set_assignee(self, issue_id: str, account_id: Optional[str]) -> Dict:
        """
        Assign issue to user
        
        Args:
            issue_id: Issue key
            account_id: User account ID (None to unassign)
            
        Returns:
            Success response
        """
        payload = {"accountId": account_id}
        return await self._request("PUT", f"issue/{issue_id}/assignee", json_data=payload)
    
    # ==================== Helper Methods ====================
    
    def _build_adf_content(self, text: str) -> Dict:
        """
        Build Atlassian Document Format content
        
        Args:
            text: Plain text content
            
        Returns:
            ADF structure
        """
        return {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "paragraph",
                    "content": [{"type": "text", "text": text}]
                }
            ]
        }
