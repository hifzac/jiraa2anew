"""
Interactive Test Client for Jira A2A Agent
Test the agent locally or against deployed instances
"""

import asyncio
import json
import httpx
from uuid import uuid4
from typing import Optional, Dict


class JiraAgentTestClient:
    """Test client for Jira A2A Agent"""
    
    def __init__(self, base_url: str):
        """
        Initialize test client
        
        Args:
            base_url: Agent base URL
        """
        self.base_url = base_url.rstrip("/")
        self.timeout = 60.0
    
    async def send_message(self, message: str) -> Dict:
        """
        Send message to agent
        
        Args:
            message: User message
            
        Returns:
            Agent response
        """
        request_payload = {
            "jsonrpc": "2.0",
            "id": str(uuid4()),
            "method": "message/send",
            "params": {
                "message": {
                    "role": "user",
                    "parts": [
                        {
                            "kind": "text",
                            "text": message
                        }
                    ],
                    "messageId": str(uuid4())
                }
            }
        }
        
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                self.base_url,
                json=request_payload,
                headers={"Content-Type": "application/json"}
            )
            return response.json()
    
    async def fetch_agent_card(self) -> Dict:
        """
        Fetch agent card
        
        Returns:
            Agent card JSON
        """
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{self.base_url}/.well-known/agent.json")
            return response.json()
    
    async def health_check(self) -> Dict:
        """
        Check agent health
        
        Returns:
            Health status
        """
        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                response = await client.get(f"{self.base_url}/health")
                return {
                    "status": "healthy",
                    "code": response.status_code,
                    "url": self.base_url
                }
            except Exception as e:
                return {
                    "status": "error",
                    "error": str(e),
                    "url": self.base_url
                }
    
    def parse_response(self, response: Dict) -> str:
        """
        Parse and format agent response
        
        Args:
            response: Raw JSON response
            
        Returns:
            Formatted text
        """
        if "result" in response:
            result = response["result"]
            
            # Handle different result structures
            if isinstance(result, dict):
                if "parts" in result:
                    text_parts = []
                    for part in result["parts"]:
                        if "text" in part:
                            text_parts.append(part["text"])
                        elif isinstance(part, dict) and "root" in part:
                            root = part["root"]
                            if isinstance(root, dict) and "text" in root:
                                text_parts.append(root["text"])
                    return "\n".join(text_parts) if text_parts else str(result)
                
                # Direct text in result
                if "text" in result:
                    return result["text"]
            
            return str(result)
        
        elif "error" in response:
            error = response["error"]
            code = error.get("code", "unknown")
            message = error.get("message", "Unknown error")
            return f"❌ Error [{code}]: {message}"
        
        return str(response)


async def interactive_session(client: JiraAgentTestClient):
    """
    Run interactive chat session
    
    Args:
        client: Test client instance
    """
    print("\n" + "=" * 70)
    print("🎫 Jira A2A Agent - Interactive Test Client")
    print("=" * 70)
    print(f"Connected to: {client.base_url}")
    print("\nCommands:")
    print("  • Type your Jira queries naturally")
    print("  • 'card' - Display agent card")
    print("  • 'health' - Check server health")
    print("  • 'examples' - Show example queries")
    print("  • 'quit' or 'exit' - End session")
    print("=" * 70 + "\n")
    
    while True:
        try:
            user_input = input("You: ").strip()
            
            if not user_input:
                continue
            
            # Handle special commands
            if user_input.lower() in ["quit", "exit", "q"]:
                print("\n👋 Goodbye!\n")
                break
            
            if user_input.lower() == "card":
                print("\nFetching agent card...\n")
                card = await client.fetch_agent_card()
                print(json.dumps(card, indent=2))
                print()
                continue
            
            if user_input.lower() == "health":
                print("\nChecking health...\n")
                health = await client.health_check()
                print(f"Status: {health['status']}")
                if 'code' in health:
                    print(f"HTTP Code: {health['code']}")
                if 'error' in health:
                    print(f"Error: {health['error']}")
                print()
                continue
            
            if user_input.lower() == "examples":
                show_examples()
                continue
            
            # Send message to agent
            print("\n🤖 Agent: Processing...\n")
            response = await client.send_message(user_input)
            formatted = client.parse_response(response)
            print(f"🤖 Agent: {formatted}\n")
        
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!\n")
            break
        
        except Exception as e:
            print(f"\n❌ Error: {str(e)}\n")


def show_examples():
    """Display example queries"""
    examples = """
📋 Example Queries:

Projects:
  • "List all my Jira projects"
  • "Show available projects"

Searching:
  • "Find all bugs in project DEMO"
  • "Show me issues assigned to me"
  • "Search for high priority tasks"
  • "List open issues in TEST project"

Issue Details:
  • "Get details for DEMO-123"
  • "Show me issue TEST-456"
  • "What's the status of PROJ-789?"

Creating Issues:
  • "Create a bug in DEMO: Login button not working"
  • "Create task: Write API documentation"
  • "New issue in TEST: Implement user authentication"

Updating:
  • "Update DEMO-123 summary to 'Fix login validation'"
  • "Change PROJ-456 priority to High"
  • "Edit description of TEST-789"

Comments:
  • "Add comment to DEMO-123: Fixed in latest build"
  • "Comment on TEST-456: Reviewed and approved"

Workflow:
  • "Move DEMO-123 to In Progress"
  • "Mark TEST-456 as Done"
  • "Transition PROJ-789 to Review"

Assignment:
  • "Assign DEMO-123 to john@company.com"
  • "Assign TEST-456 to me"
  • "Unassign PROJ-789"
"""
    print(examples)


async def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Jira A2A Agent Test Client",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python client.py
  python client.py --url http://localhost:8080
  python client.py -m "List all projects"
  python client.py --card
        """
    )
    
    parser.add_argument(
        "--url",
        default="http://localhost:8080",
        help="Agent URL (default: http://localhost:8080)"
    )
    
    parser.add_argument(
        "--message", "-m",
        help="Send single message and exit"
    )
    
    parser.add_argument(
        "--card",
        action="store_true",
        help="Fetch and display agent card"
    )
    
    parser.add_argument(
        "--health",
        action="store_true",
        help="Check agent health"
    )
    
    args = parser.parse_args()
    
    # Initialize client
    client = JiraAgentTestClient(args.url)
    
    # Handle card display
    if args.card:
        card = await client.fetch_agent_card()
        print(json.dumps(card, indent=2))
        return
    
    # Handle health check
    if args.health:
        health = await client.health_check()
        print(json.dumps(health, indent=2))
        return
    
    # Handle single message
    if args.message:
        response = await client.send_message(args.message)
        formatted = client.parse_response(response)
        print(formatted)
        return
    
    # Run interactive session
    await interactive_session(client)


if __name__ == "__main__":
    asyncio.run(main())
