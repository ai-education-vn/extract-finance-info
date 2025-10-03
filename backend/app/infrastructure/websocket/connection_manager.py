from typing import Dict, List
from fastapi import WebSocket, WebSocketDisconnect
import json
import asyncio
from datetime import datetime

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, document_id: str):
        await websocket.accept()
        if document_id not in self.active_connections:
            self.active_connections[document_id] = []
        self.active_connections[document_id].append(websocket)
        print(f"Client connected to document {document_id}")
    
    def disconnect(self, websocket: WebSocket, document_id: str):
        if document_id in self.active_connections:
            if websocket in self.active_connections[document_id]:
                self.active_connections[document_id].remove(websocket)
            if not self.active_connections[document_id]:
                del self.active_connections[document_id]
    
    async def send_progress_update(self, document_id: str, status: str, progress: dict = None):
        if document_id in self.active_connections:
            message = {
                "type": "progress_update",
                "document_id": document_id,
                "status": status,
                "progress": progress or {},
                "timestamp": datetime.utcnow().isoformat()
            }
            
            disconnected = []
            for connection in self.active_connections[document_id]:
                try:
                    await connection.send_text(json.dumps(message))
                except:
                    disconnected.append(connection)
            
            # Remove disconnected clients
            for connection in disconnected:
                self.disconnect(connection, document_id)

# Global instance
manager = ConnectionManager()