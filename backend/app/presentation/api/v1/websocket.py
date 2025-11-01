from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from ....infrastructure.websocket.connection_manager import manager
import uuid
import json
import asyncio
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

@router.websocket("/ws/{document_id}")
async def websocket_endpoint(websocket: WebSocket, document_id: str):
    """
    Enhanced WebSocket endpoint với reconnection support và progress restoration
    Hoàn toàn tương thích với cấu trúc hiện tại
    """
    await manager.connect(websocket, document_id)
    
    # Tạo task để ping định kỳ
    async def ping_client():
        """Ping client mỗi 30 giây để keep connection alive"""
        try:
            while True:
                await asyncio.sleep(30)
                if websocket.client_state.name != "DISCONNECTED":
                    ping_msg = {
                        "type": "ping",
                        "timestamp": manager.progress_cache.get(document_id, {}).get("timestamp")
                    }
                    await websocket.send_text(json.dumps(ping_msg))
                else:
                    break
        except Exception as e:
            logger.debug(f"Ping task ended for document {document_id}: {e}")
    
    # Bắt đầu ping task
    ping_task = asyncio.create_task(ping_client())
    
    try:
        while True:
            # Nhận message từ client
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=60.0)
                
                # Xử lý message từ client
                try:
                    message = json.loads(data)
                    
                    if message.get("type") == "pong":
                        # Client đã pong lại
                        continue
                    elif message.get("type") == "request_progress":
                        # Client yêu cầu progress hiện tại
                        cached = manager.get_cached_progress(document_id)
                        if cached:
                            response = cached.copy()
                            response["type"] = "progress_restored"
                            await websocket.send_text(json.dumps(response))
                        continue
                    elif message.get("type") == "request_history":
                        # Client yêu cầu lịch sử progress
                        history = manager.get_progress_history(document_id)
                        response = {
                            "type": "progress_history",
                            "document_id": document_id,
                            "history": history
                        }
                        await websocket.send_text(json.dumps(response))
                        continue
                    else:
                        # Echo back acknowledgment (backward compatibility)
                        await websocket.send_text(f'ack: {data}')
                        
                except json.JSONDecodeError:
                    # Non-JSON message (backward compatibility)
                    await websocket.send_text(f'ack: {data}')
                    
            except asyncio.TimeoutError:
                # Timeout - gửi ping
                try:
                    ping_msg = {
                        "type": "ping",
                        "timestamp": manager.progress_cache.get(document_id, {}).get("timestamp")
                    }
                    await websocket.send_text(json.dumps(ping_msg))
                except:
                    break
                    
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for document {document_id}")
    except Exception as e:
        logger.error(f"WebSocket error for document {document_id}: {e}")
    finally:
        # Cleanup
        ping_task.cancel()
        manager.disconnect(websocket, document_id)