"""
A2A Agent Executor
Bridges A2A protocol requests with Jira Intelligent Agent
"""

import logging
from typing_extensions import override
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.utils import new_agent_text_message
from jira_intelligent_agent import JiraIntelligentAgent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class JiraA2AExecutor(AgentExecutor):
    """
    A2A compliant executor for Jira operations
    Processes message/send and message/sendStream requests
    """
    
    def __init__(self):
        """Initialize with Jira AI agent"""
        self.agent = JiraIntelligentAgent()
        logger.info("JiraA2AExecutor initialized successfully")
    
    def _extract_text_from_message(self, context: RequestContext) -> str:
        """
        Extract user text from A2A request context
        
        Args:
            context: A2A request context
            
        Returns:
            Extracted text message
        """
        # Try SDK method first
        try:
            return context.get_user_input()
        except AttributeError:
            pass
        
        # Fallback: manual extraction
        message = context.message
        if not message or not message.parts:
            return ""
        
        text_chunks = []
        for part in message.parts:
            # Handle different part structures
            if hasattr(part, 'root') and hasattr(part.root, 'text'):
                text_chunks.append(part.root.text)
            elif hasattr(part, 'text'):
                text_chunks.append(part.text)
            elif isinstance(part, dict):
                if 'text' in part:
                    text_chunks.append(part['text'])
                elif 'root' in part and isinstance(part['root'], dict) and 'text' in part['root']:
                    text_chunks.append(part['root']['text'])
        
        return " ".join(text_chunks).strip()
    
    @override
    async def execute(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        """
        Execute agent logic for incoming request
        
        Processes user message through Jira AI agent and publishes
        response to event queue for delivery back to client.
        
        Args:
            context: Request context with user message
            event_queue: Queue for publishing response events
        """
        try:
            # Extract user's message
            user_text = self._extract_text_from_message(context)
            
            if not user_text:
                logger.warning("Empty message received")
                await event_queue.enqueue_event(
                    new_agent_text_message("Please provide a Jira query or command.")
                )
                return
            
            logger.info(f"Processing user message: {user_text[:80]}...")
            
            # Process through AI agent
            agent_response = await self.agent.process_message(user_text)
            
            # Publish response
            await event_queue.enqueue_event(
                new_agent_text_message(agent_response)
            )
            
            logger.info("Response delivered successfully")
        
        except Exception as e:
            logger.error(f"Execution error: {str(e)}", exc_info=True)
            await event_queue.enqueue_event(
                new_agent_text_message(f"❌ Error processing request: {str(e)}")
            )
    
    @override
    async def cancel(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        """
        Handle cancellation requests
        
        Args:
            context: Request context
            event_queue: Event queue
        """
        logger.info("Cancellation requested - not supported")
        raise Exception("Cancellation not supported by this agent")
