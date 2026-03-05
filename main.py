# main.py
from fastapi import FastAPI
from pydantic import BaseModel
from agent_service import agent  # מייבאים את הפונקציה שבנית

app = FastAPI()

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# מודל לקלט שמגיע מהלקוח
class MessageRequest(BaseModel):
    message: str


# endpoint מסוג POST
@app.post("/agent")
def run_agent(request: MessageRequest):
    response = agent(request.message)
    return {"response": response}
