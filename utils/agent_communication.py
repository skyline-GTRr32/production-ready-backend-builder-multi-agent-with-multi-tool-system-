"""
Agent-to-agent communication system with message routing and logging.
Enables direct agent communication while maintaining orchestrator oversight.
"""

import asyncio
import json
import logging
import time
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, asdict
from enum import Enum
from pathlib import Path

from utils.memory_manager import memory_manager


class MessageType(Enum):
    """Types of messages between agents."""
    REQUEST = "request"
    RESPONSE = "response"
    NOTIFICATION = "notification"
    ERROR = "error"
    SYSTEM = "system"


class MessagePriority(Enum):
    """Message priority levels."""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    URGENT = 4


@dataclass
class AgentMessage:
    """Message structure for agent communication."""
    id: str
    timestamp: float
    from_agent: str
    to_agent: str
    message_type: MessageType
    priority: MessagePriority
    subject: str
    content: Any
    metadata: Dict[str, Any]
    conversation_id: str
    requires_response: bool = False
    response_timeout: float = 30.0


@dataclass
class MessageResponse:
    """Response to an agent message."""
    original_message_id: str
    timestamp: float
    from_agent: str
    content: Any
    success: bool
    error_message: Optional[str] = None


class MessageBus:
    """Central message bus for agent communication."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.subscribers: Dict[str, List[Callable]] = {}
        self.message_history: List[AgentMessage] = []
        self.pending_responses: Dict[str, asyncio.Future] = {}
        self.agent_status: Dict[str, str] = {}
        
    def register_agent(self, agent_name: str, message_handler: Callable):
        """Register an agent with the message bus."""
        if agent_name not in self.subscribers:
            self.subscribers[agent_name] = []
        
        self.subscribers[agent_name].append(message_handler)
        self.agent_status[agent_name] = "active"
        
        self.logger.info(f"Agent {agent_name} registered with message bus")
    
    def unregister_agent(self, agent_name: str):
        """Unregister an agent from the message bus."""
        if agent_name in self.subscribers:
            del self.subscribers[agent_name]
        
        self.agent_status[agent_name] = "inactive"
        self.logger.info(f"Agent {agent_name} unregistered from message bus")
    
    async def send_message(self, message: AgentMessage) -> Optional[MessageResponse]:
        """Send a message between agents."""
        
        # Log the message
        self.message_history.append(message)
        memory_manager.add_conversation_turn(
            agent=f"{message.from_agent}->{message.to_agent}",
            role="message",
            content=json.dumps(asdict(message), default=str),
            metadata={"message_type": message.message_type.value}
        )
        
        self.logger.info(
            f"Message {message.id}: {message.from_agent} -> {message.to_agent} "
            f"({message.message_type.value})"
        )
        
        # Check if target agent is registered
        if message.to_agent not in self.subscribers:
            error_msg = f"Agent {message.to_agent} not registered"
            self.logger.error(error_msg)
            
            if message.requires_response:
                return MessageResponse(
                    original_message_id=message.id,
                    timestamp=time.time(),
                    from_agent="system",
                    content=None,
                    success=False,
                    error_message=error_msg
                )
            return None
        
        # Deliver message to target agent
        try:
            # Create response future if response is required
            response_future = None
            if message.requires_response:
                response_future = asyncio.Future()
                self.pending_responses[message.id] = response_future
            
            # Send to all handlers for the target agent
            for handler in self.subscribers[message.to_agent]:
                asyncio.create_task(handler(message))
            
            # Wait for response if required
            if message.requires_response and response_future:
                try:
                    response = await asyncio.wait_for(
                        response_future, 
                        timeout=message.response_timeout
                    )
                    return response
                    
                except asyncio.TimeoutError:
                    self.logger.error(f"Message {message.id} timed out waiting for response")
                    return MessageResponse(
                        original_message_id=message.id,
                        timestamp=time.time(),
                        from_agent="system",
                        content=None,
                        success=False,
                        error_message="Response timeout"
                    )
                finally:
                    # Clean up pending response
                    if message.id in self.pending_responses:
                        del self.pending_responses[message.id]
            
            return None  # No response required
            
        except Exception as e:
            self.logger.error(f"Error delivering message {message.id}: {e}")
            
            if message.requires_response:
                return MessageResponse(
                    original_message_id=message.id,
                    timestamp=time.time(),
                    from_agent="system",
                    content=None,
                    success=False,
                    error_message=str(e)
                )
            return None
    
    async def send_response(self, response: MessageResponse):
        """Send a response to a pending message."""
        
        if response.original_message_id in self.pending_responses:
            future = self.pending_responses[response.original_message_id]
            if not future.done():
                future.set_result(response)
                
                self.logger.info(
                    f"Response sent for message {response.original_message_id} "
                    f"from {response.from_agent}"
                )
        else:
            self.logger.warning(
                f"No pending response found for message {response.original_message_id}"
            )
    
    def get_message_history(self, agent_name: str = None, 
                          limit: int = 50) -> List[AgentMessage]:
        """Get message history, optionally filtered by agent."""
        
        messages = self.message_history
        
        if agent_name:
            messages = [
                msg for msg in messages 
                if msg.from_agent == agent_name or msg.to_agent == agent_name
            ]
        
        return messages[-limit:]
    
    def get_agent_status(self) -> Dict[str, str]:
        """Get status of all registered agents."""
        return self.agent_status.copy()


class AgentCommunicator:
    """Communication interface for individual agents."""
    
    def __init__(self, agent_name: str, message_bus: MessageBus):
        self.agent_name = agent_name
        self.message_bus = message_bus
        self.logger = logging.getLogger(f"{__name__}.{agent_name}")
        self.conversation_id = f"conv_{int(time.time())}_{agent_name}"
        
        # Register with message bus
        self.message_bus.register_agent(agent_name, self._handle_message)
    
    async def send_request(self, to_agent: str, subject: str, content: Any,
                          priority: MessagePriority = MessagePriority.NORMAL,
                          timeout: float = 30.0) -> Optional[MessageResponse]:
        """Send a request to another agent and wait for response."""
        
        message = AgentMessage(
            id=f"msg_{int(time.time())}_{id(self)}",
            timestamp=time.time(),
            from_agent=self.agent_name,
            to_agent=to_agent,
            message_type=MessageType.REQUEST,
            priority=priority,
            subject=subject,
            content=content,
            metadata={},
            conversation_id=self.conversation_id,
            requires_response=True,
            response_timeout=timeout
        )
        
        return await self.message_bus.send_message(message)
    
    async def send_notification(self, to_agent: str, subject: str, content: Any,
                              priority: MessagePriority = MessagePriority.NORMAL):
        """Send a notification to another agent (no response expected)."""
        
        message = AgentMessage(
            id=f"msg_{int(time.time())}_{id(self)}",
            timestamp=time.time(),
            from_agent=self.agent_name,
            to_agent=to_agent,
            message_type=MessageType.NOTIFICATION,
            priority=priority,
            subject=subject,
            content=content,
            metadata={},
            conversation_id=self.conversation_id,
            requires_response=False
        )
        
        await self.message_bus.send_message(message)
    
    async def broadcast_notification(self, subject: str, content: Any,
                                   exclude_agents: List[str] = None):
        """Broadcast a notification to all agents."""
        
        exclude_agents = exclude_agents or []
        exclude_agents.append(self.agent_name)  # Don't send to self
        
        for agent_name in self.message_bus.subscribers:
            if agent_name not in exclude_agents:
                await self.send_notification(agent_name, subject, content)
    
    async def _handle_message(self, message: AgentMessage):
        """Handle incoming messages (to be overridden by specific agents)."""
        
        self.logger.info(
            f"Received {message.message_type.value} from {message.from_agent}: "
            f"{message.subject}"
        )
        
        # Default response for requests
        if message.requires_response:
            response = MessageResponse(
                original_message_id=message.id,
                timestamp=time.time(),
                from_agent=self.agent_name,
                content={"status": "received", "message": "Default response"},
                success=True
            )
            
            await self.message_bus.send_response(response)
    
    def set_message_handler(self, handler: Callable):
        """Set a custom message handler for this agent."""
        
        # Unregister current handler and register new one
        self.message_bus.unregister_agent(self.agent_name)
        self.message_bus.register_agent(self.agent_name, handler)


class ConversationVisualizer:
    """Visualizes agent conversations and message flows."""
    
    def __init__(self, message_bus: MessageBus):
        self.message_bus = message_bus
        self.logger = logging.getLogger(__name__)
    
    def generate_conversation_graph(self, output_file: str = "conversation_graph.json"):
        """Generate a conversation graph for visualization."""
        
        messages = self.message_bus.get_message_history()
        
        # Build graph structure
        nodes = set()
        edges = []
        
        for message in messages:
            nodes.add(message.from_agent)
            nodes.add(message.to_agent)
            
            edges.append({
                "from": message.from_agent,
                "to": message.to_agent,
                "type": message.message_type.value,
                "subject": message.subject,
                "timestamp": message.timestamp,
                "priority": message.priority.value
            })
        
        graph_data = {
            "nodes": [{"id": node, "label": node} for node in nodes],
            "edges": edges,
            "metadata": {
                "generated_at": time.time(),
                "total_messages": len(messages),
                "agents": list(nodes)
            }
        }
        
        # Save to file
        with open(output_file, 'w') as f:
            json.dump(graph_data, f, indent=2)
        
        self.logger.info(f"Conversation graph saved to {output_file}")
        return graph_data
    
    def generate_timeline(self, output_file: str = "conversation_timeline.json"):
        """Generate a timeline of agent interactions."""
        
        messages = self.message_bus.get_message_history()
        
        timeline = []
        for message in messages:
            timeline.append({
                "timestamp": message.timestamp,
                "from": message.from_agent,
                "to": message.to_agent,
                "type": message.message_type.value,
                "subject": message.subject,
                "priority": message.priority.value
            })
        
        # Sort by timestamp
        timeline.sort(key=lambda x: x["timestamp"])
        
        timeline_data = {
            "timeline": timeline,
            "metadata": {
                "generated_at": time.time(),
                "total_events": len(timeline),
                "duration": timeline[-1]["timestamp"] - timeline[0]["timestamp"] if timeline else 0
            }
        }
        
        # Save to file
        with open(output_file, 'w') as f:
            json.dump(timeline_data, f, indent=2)
        
        self.logger.info(f"Conversation timeline saved to {output_file}")
        return timeline_data


# Global message bus instance
message_bus = MessageBus()
conversation_visualizer = ConversationVisualizer(message_bus)
