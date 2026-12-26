
import json
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from app.graph import graph
from uuid import uuid4

app = FastAPI()


@app.websocket("/ws/chat")
async def chat(ws: WebSocket):
    await ws.accept()

    # Default thread for this WebSocket connection
    connection_thread_id = str(uuid4())

    try:
        while True:
            raw_data = await ws.receive_text()

            try:
                payload = json.loads(raw_data)

            except json.JSONDecodeError:
                await ws.send_json({
                    "status": "error",
                    "response": "invalid json syntax"
                })
                continue

            # Get user_id from incoming payload
            user_id = payload.get("user_id")

            # Check whether user_id is provided
            if not isinstance(user_id, str) or not user_id.strip():
                await ws.send_json({
                    "status": "error",
                    "response": "user_id is required"
                })
                continue

            # Get thread_id or use the connection's default thread
            client_thread_id = payload.get("thread_id") or connection_thread_id

            if not isinstance(client_thread_id, str):
                await ws.send_json({
                    "status": "error",
                    "response": "thread_id must be a string"
                })
                continue

            # Keep LangGraph conversations isolated between users
            thread_id = f"{user_id}:{client_thread_id}"

            sessionconfig = {
                "configurable": {
                    "thread_id": thread_id
                }
            }

            result = await graph.ainvoke({
                "user_id": user_id,
                "message": payload.get("message"),
                "generatedResp": "",
                "response": "",
                "input_validate": False,
                "output_validate": False,
                "generation_failed": False,
                "risk_category": "none",
                "status": "error"
            }, config=sessionconfig)

            await ws.send_json({
                "status": result["status"],
                "response": result["response"]
            })

    except WebSocketDisconnect:
        pass
