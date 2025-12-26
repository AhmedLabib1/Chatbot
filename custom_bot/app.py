import os
import tempfile
import datetime
import requests
import json
import fitz  # PyMuPDF
import re
import uvicorn

from fastapi import FastAPI, HTTPException, Request, File, UploadFile
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from typing import List, Dict
from contextlib import contextmanager

# Initialize FastAPI app
app = FastAPI(title="Chatbot API")

# Define paths for static files and templates
BASE_DIR = os.path.dirname(__file__)
STATIC_DIR = os.path.join(BASE_DIR, '../frontend/static')
TEMPLATES_DIR = os.path.join(BASE_DIR, '../frontend/templates')

# Mount static files and templates
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=TEMPLATES_DIR)

# Data models
class ChatRequest(BaseModel):
    user_input: str

class ChatResponse(BaseModel):
    response: str

# Chat history storage
class ChatHistory:
    def __init__(self):
        self.messages: List[Dict[str, str]] = []

# Initialize chat history
chat_history = ChatHistory()

@contextmanager
def temp_file(suffix: str):
    """Context manager for temporary file handling"""
    temp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    try:
        yield temp
    finally:
        os.unlink(temp.name)

def save_chat_log(user_msg: str, bot_reply: str) -> None:
    """Save chat interaction to a log file"""
    try:
        os.makedirs("chat_logs", exist_ok=True)
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%-M-%S")
        log_path = os.path.join("chat_logs", f"log_{timestamp}.txt")
        with open(log_path, "w", encoding="utf-8") as f:
            f.write(f"User:\n{user_msg}\n\nBot:\n{bot_reply}\n")
    except Exception as e:
        print(f"Error saving chat log: {str(e)}")

def format_response(text: str) -> str:
    """Format the response into paragraphs and lists, converting **text** to <strong>text</strong>."""
    print(f"Input text: '{text}'")  # Debug
    if not text:
        return "<main><p>Sorry, no response available.</p></main>"
    text = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', text)
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    print(f"Processed lines: {lines}")  # Debug
    if not lines:
        return "<main><p>No content to format.</p></main>"
    
    formatted = ["<main>"]
    current_list = []
    in_list = False
    
    for line in lines:
        if line.startswith("- "):
            if not in_list:
                in_list = True
                current_list = []
            current_list.append(line[2:])  # Remove "- "
        else:
            if in_list:
                formatted.append("<ul>" + "".join(f"<li>{item}</li>" for item in current_list) + "</ul>")
                in_list = False
                current_list = []
            formatted.append(f"<p>{line}</p>")
    
    if in_list and current_list:
        formatted.append("<ul>" + "".join(f"<li>{item}</li>" for item in current_list) + "</ul>")
    
    formatted.append("</main>")
    result = "".join(formatted)
    print(f"DEBUG: Formatted response: {result}")  # Debug
    return result

def get_ollama_response(user_input: str, context_messages: List[Dict[str, str]]) -> str:
    """Fetch response from Ollama API and format it."""
    try:
        messages = context_messages + [{"role": "user", "content": user_input}]
        response = requests.post(
            "http://localhost:11434/api/chat",
            json={"model": "llama3:8b", "messages": messages, "stream": True},
            stream=True,
            timeout=10
        )
        response.raise_for_status()
        reply = ""
        for line in response.iter_lines():
            if line:
                chunk = json.loads(line.decode("utf-8"))
                if "message" in chunk and "content" in chunk["message"]:
                    reply += chunk["message"]["content"]
                if chunk.get("done", False):
                    break
        if not reply.strip():
            return format_response("Sorry, no response received from the model.")
        print(f"DEBUG: Raw reply: {reply}")  # Debug raw input
        return format_response(reply.strip())
    except requests.exceptions.RequestException as e:
        return format_response(f"Error connecting to Ollama: {str(e)}")
    except json.JSONDecodeError as e:
        return format_response(f"Error parsing Ollama response: {str(e)}")
    except Exception as e:
        return format_response(f"Unexpected error: {str(e)}")

@app.get("/")
async def root(request: Request):
    """Render the main page"""
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Handle chat requests"""
    try:
        chat_history.messages.append({"role": "user", "content": request.user_input})
        context_messages = chat_history.messages[-5:]  # Last 5 messages
        reply = get_ollama_response(request.user_input, context_messages)
        chat_history.messages.append({"role": "assistant", "content": reply})
        save_chat_log(request.user_input, reply)
        return ChatResponse(response=reply)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")

@app.post("/upload-pdf", response_model=ChatResponse)
async def upload_pdf(file: UploadFile = File(...)):
    """Handle PDF uploads and extract text for processing"""
    try:
        if not file.filename.endswith(".pdf"):
            raise HTTPException(status_code=400, detail="Only PDF files are supported")

        with temp_file(suffix=".pdf") as tmp:
            tmp.write(await file.read())
            with fitz.open(tmp.name) as doc:
                text = "".join(page.get_text("text") for page in doc)
                user_input = text.strip()[:5000]

        chat_history.messages.append({"role": "user", "content": user_input})
        context_messages = chat_history.messages[-5:]  # Last 5 messages
        reply = get_ollama_response(user_input, context_messages)
        chat_history.messages.append({"role": "assistant", "content": reply})
        save_chat_log(user_input, reply)
        return ChatResponse(response=reply)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing PDF: {str(e)}")

@app.post("/clear-history")
async def clear_history():
    """Clear the chat history"""
    try:
        chat_history.messages = []
        return {"message": "Chat history cleared successfully."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error clearing history: {str(e)}")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)