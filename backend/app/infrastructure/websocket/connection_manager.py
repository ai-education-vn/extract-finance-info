from typing import Dict, List
from fastapi import WebSocket, WebSocketDisconnect
import json
import asyncio
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}
        # Thêm progress cache để lưu trữ progress gần nhất
        self.progress_cache: Dict[str, dict] = {}
        # Lưu trữ lịch sử progress cho reconnection
        self.progress_history: Dict[str, List[dict]] = {}
        
    async def connect(self, websocket: WebSocket, document_id: str):
        await websocket.accept()
        if document_id not in self.active_connections:
            self.active_connections[document_id] = []
        self.active_connections[document_id].append(websocket)
        
        # Gửi progress cache nếu có (để restore progress khi reconnect)
        if document_id in self.progress_cache:
            try:
                cached_message = self.progress_cache[document_id].copy()
                cached_message["type"] = "progress_restored"
                await websocket.send_text(json.dumps(cached_message))
                logger.info(f"Sent cached progress to reconnected client for document {document_id}")
            except Exception as e:
                logger.error(f"Failed to send cached progress: {e}")
        
        logger.info(f"Client connected to document {document_id}. Total connections: {len(self.active_connections[document_id])}")
    
    def disconnect(self, websocket: WebSocket, document_id: str):
        if document_id in self.active_connections:
            if websocket in self.active_connections[document_id]:
                self.active_connections[document_id].remove(websocket)
                logger.info(f"Client disconnected from document {document_id}. Remaining: {len(self.active_connections[document_id])}")
            if not self.active_connections[document_id]:
                del self.active_connections[document_id]
                logger.info(f"No more connections for document {document_id}")
    
    async def send_progress_update(self, document_id: str, status: str, progress: dict = None):
        if document_id in self.active_connections:
            message = {
                "type": "progress_update",
                "document_id": document_id,
                "status": status,
                "progress": progress or {},
                "timestamp": datetime.utcnow().isoformat()
            }
            
            # Cache progress cho reconnection
            self.progress_cache[document_id] = message.copy()
            
            # Lưu vào history (giữ tối đa 20 records gần nhất)
            if document_id not in self.progress_history:
                self.progress_history[document_id] = []
            self.progress_history[document_id].append(message.copy())
            if len(self.progress_history[document_id]) > 20:
                self.progress_history[document_id] = self.progress_history[document_id][-20:]
            
            disconnected = []
            sent_count = 0
            
            for connection in self.active_connections[document_id]:
                try:
                    await connection.send_text(json.dumps(message))
                    sent_count += 1
                except Exception as e:
                    logger.warning(f"Failed to send to connection: {e}")
                    disconnected.append(connection)
            
            # Remove disconnected clients
            for connection in disconnected:
                self.disconnect(connection, document_id)
                
            logger.debug(f"Progress update sent to {sent_count} clients for document {document_id}")
        else:
            # Vẫn cache progress ngay cả khi không có connection active
            message = {
                "type": "progress_update", 
                "document_id": document_id,
                "status": status,
                "progress": progress or {},
                "timestamp": datetime.utcnow().isoformat()
            }
            self.progress_cache[document_id] = message.copy()
            logger.debug(f"No active connections for document {document_id}, but progress cached")
    
    def get_cached_progress(self, document_id: str) -> dict:
        """Lấy progress đã cache cho document"""
        return self.progress_cache.get(document_id)
    
    def get_progress_history(self, document_id: str, limit: int = 10) -> List[dict]:
        """Lấy lịch sử progress"""
        if document_id in self.progress_history:
            return self.progress_history[document_id][-limit:]
        return []
    
    async def cleanup_old_cache(self, hours: int = 24):
        """Cleanup cache cũ (chạy định kỳ)"""
        cutoff = datetime.utcnow() - timedelta(hours=hours)
        
        for document_id in list(self.progress_cache.keys()):
            try:
                timestamp_str = self.progress_cache[document_id].get("timestamp", "")
                if timestamp_str:
                    timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                    if timestamp < cutoff:
                        del self.progress_cache[document_id]
                        if document_id in self.progress_history:
                            del self.progress_history[document_id]
            except Exception as e:
                logger.error(f"Error during cleanup for document {document_id}: {e}")

# Global instance
manager = ConnectionManager()