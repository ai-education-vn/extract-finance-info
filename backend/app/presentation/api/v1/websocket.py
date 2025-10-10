from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from ....infrastructure.websocket.connection_manager import manager
from ....infrastructure.websocket.enhanced_connection_manager import enhanced_manager
import uuid

router = APIRouter()

@router.websocket("/ws/{document_id}")
async def websocket_endpoint(websocket: WebSocket, document_id: str):
    """
    Root-level WS endpoint -> ws://localhost:8000/ws/{document_id}
    Keep simple: accept, register, then echo/keep-alive loop.
    """
    await manager.connect(websocket, document_id)
    try:
        while True:
            # Wait for client ping/message to keep connection alive
            data = await websocket.receive_text()
            # For now echo back a small ack
            await websocket.send_text(f'ack: {data}')
    except WebSocketDisconnect:
        manager.disconnect(websocket, document_id)
    except Exception as e:
        manager.disconnect(websocket, document_id)
        print(f"WS error: {e}")

# @router.websocket("/ws/{document_id}")
# async def websocket_endpoint(websocket: WebSocket, document_id: str):
#     """Enhanced WebSocket endpoint với subscription support"""
#     client_id = str(uuid.uuid4())
    
#     try:
#         # Connect with enhanced manager
#         await enhanced_manager.connect(websocket, client_id)
        
#         # Subscribe to document updates
#         await enhanced_manager.subscribe_to_document(client_id, document_id)
        
#         # Keep connection alive
#         while True:
#             data = await websocket.receive_text()
#             # Echo acknowledgment
#             await websocket.send_text(f'ack: {data}')
            
#     except WebSocketDisconnect:
#         await enhanced_manager.disconnect(client_id)
#     except Exception as e:
#         await enhanced_manager.disconnect(client_id)
#         print(f"WS error: {e}")