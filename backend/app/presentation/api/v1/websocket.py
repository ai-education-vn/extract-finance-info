from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from ....infrastructure.websocket.connection_manager import manager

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