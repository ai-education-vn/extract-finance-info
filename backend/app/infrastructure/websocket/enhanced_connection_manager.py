import asyncio
import json
import uuid
from typing import Dict, List, Optional, Any
from fastapi import WebSocket, WebSocketDisconnect
from enum import Enum

class MessageType(str, Enum):
    PROGRESS = "progress"
    ERROR = "error"
    COMPLETE = "complete"
    STATUS = "status"
    HEARTBEAT = "heartbeat"

class WebSocketMessage:
    def __init__(self, message_type: MessageType, data: Dict[str, Any], 
                 document_id: Optional[str] = None, correlation_id: Optional[str] = None):
        self.message_type = message_type
        self.data = data
        self.document_id = document_id
        self.correlation_id = correlation_id or str(uuid.uuid4())
        self.timestamp = asyncio.get_event_loop().time()
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.message_type.value,
            "data": self.data,
            "document_id": self.document_id,
            "correlation_id": self.correlation_id,
            "timestamp": self.timestamp
        }

class EnhancedConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        self.document_subscriptions: Dict[str, List[str]] = {}  # document_id -> [client_ids]
        self.heartbeat_tasks: Dict[str, asyncio.Task] = {}
        self.message_queue: Dict[str, List[WebSocketMessage]] = {}  # client_id -> messages
    
    async def connect(self, websocket: WebSocket, client_id: str) -> str:
        """Connect client and return client_id"""
        await websocket.accept()
        self.active_connections[client_id] = websocket
        self.message_queue[client_id] = []
        
        # Start heartbeat
        self.heartbeat_tasks[client_id] = asyncio.create_task(self._heartbeat(client_id))
        
        # Send welcome message
        welcome_msg = WebSocketMessage(
            MessageType.STATUS,
            {"status": "connected", "client_id": client_id}
        )
        await self._send_message_to_client(client_id, welcome_msg)
        
        return client_id
    
    async def disconnect(self, client_id: str):
        """Disconnect client and cleanup"""
        # Cancel heartbeat
        if client_id in self.heartbeat_tasks:
            self.heartbeat_tasks[client_id].cancel()
            del self.heartbeat_tasks[client_id]
        
        # Remove from connections
        if client_id in self.active_connections:
            del self.active_connections[client_id]
        
        # Remove from subscriptions
        for document_id, subscribers in self.document_subscriptions.items():
            if client_id in subscribers:
                subscribers.remove(client_id)
        
        # Clear message queue
        if client_id in self.message_queue:
            del self.message_queue[client_id]
    
    async def subscribe_to_document(self, client_id: str, document_id: str):
        """Subscribe client to document updates"""
        if document_id not in self.document_subscriptions:
            self.document_subscriptions[document_id] = []
        
        if client_id not in self.document_subscriptions[document_id]:
            self.document_subscriptions[document_id].append(client_id)
        
        # Send subscription confirmation
        msg = WebSocketMessage(
            MessageType.STATUS,
            {"status": "subscribed", "document_id": document_id},
            document_id=document_id
        )
        await self._send_message_to_client(client_id, msg)
    
    async def send_progress_update(self, document_id: str, current: int, total: int, 
                                 message: str, additional_data: Optional[Dict] = None):
        """Send progress update to all subscribers of a document"""
        progress_data = {
            "current": current,
            "total": total,
            "percentage": round((current / total) * 100, 2) if total > 0 else 0,
            "message": message,
            "stage": self._determine_stage(current, total),
            **(additional_data or {})
        }
        
        msg = WebSocketMessage(
            MessageType.PROGRESS,
            progress_data,
            document_id=document_id
        )
        
        await self._broadcast_to_document_subscribers(document_id, msg)
    
    async def send_completion_update(self, document_id: str, result_data: Dict[str, Any]):
        """Send completion notification"""
        msg = WebSocketMessage(
            MessageType.COMPLETE,
            {
                "status": "completed",
                "result_summary": self._create_result_summary(result_data),
                "download_ready": True
            },
            document_id=document_id
        )
        
        await self._broadcast_to_document_subscribers(document_id, msg)
    
    async def send_error_update(self, document_id: str, error_message: str, error_code: Optional[str] = None):
        """Send error notification"""
        msg = WebSocketMessage(
            MessageType.ERROR,
            {
                "error": error_message,
                "error_code": error_code,
                "status": "failed"
            },
            document_id=document_id
        )
        
        await self._broadcast_to_document_subscribers(document_id, msg)
    
    async def _broadcast_to_document_subscribers(self, document_id: str, message: WebSocketMessage):
        """Broadcast message to all subscribers of a document"""
        if document_id not in self.document_subscriptions:
            return
        
        disconnected_clients = []
        
        for client_id in self.document_subscriptions[document_id]:
            try:
                await self._send_message_to_client(client_id, message)
            except WebSocketDisconnect:
                disconnected_clients.append(client_id)
            except Exception as e:
                print(f"Error sending message to client {client_id}: {e}")
                disconnected_clients.append(client_id)
        
        # Clean up disconnected clients
        for client_id in disconnected_clients:
            await self.disconnect(client_id)
    
    async def _send_message_to_client(self, client_id: str, message: WebSocketMessage):
        """Send message to specific client"""
        if client_id not in self.active_connections:
            return
        
        websocket = self.active_connections[client_id]
        
        try:
            await websocket.send_text(json.dumps(message.to_dict()))
        except WebSocketDisconnect:
            await self.disconnect(client_id)
            raise
        except Exception as e:
            print(f"Error sending WebSocket message to {client_id}: {e}")
            await self.disconnect(client_id)
            raise
    
    async def _heartbeat(self, client_id: str):
        """Send periodic heartbeat to keep connection alive"""
        try:
            while client_id in self.active_connections:
                await asyncio.sleep(30)  # 30 second heartbeat
                
                if client_id in self.active_connections:
                    heartbeat_msg = WebSocketMessage(
                        MessageType.HEARTBEAT,
                        {"timestamp": asyncio.get_event_loop().time()}
                    )
                    await self._send_message_to_client(client_id, heartbeat_msg)
        except asyncio.CancelledError:
            pass
        except Exception as e:
            print(f"Heartbeat error for client {client_id}: {e}")
            await self.disconnect(client_id)
    
    def _determine_stage(self, current: int, total: int) -> str:
        """Determine current processing stage based on progress"""
        if total == 0:
            return "initializing"
        
        percentage = (current / total) * 100
        
        if percentage < 10:
            return "starting"
        elif percentage < 30:
            return "extracting_baseline"
        elif percentage < 60:
            return "extracting_extended"
        elif percentage < 90:
            return "calculating"
        elif percentage < 100:
            return "finalizing"
        else:
            return "completed"
    
    def _create_result_summary(self, result_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create summary of extraction results"""
        summary = {
            "extraction_type": "comprehensive",
            "includes_camel": True,
            "includes_basel_ii": True
        }
        
        # Add ratio counts if available
        if "CAMEL_RATIOS" in result_data:
            summary["camel_ratios_count"] = len([v for v in result_data["CAMEL_RATIOS"].values() if v != 0])
        
        if "BASEL_II_RATIOS" in result_data:
            summary["basel_ratios_count"] = len([v for v in result_data["BASEL_II_RATIOS"].values() if v != 0])
        
        return summary

# Global instance
enhanced_manager = EnhancedConnectionManager()