from __future__ import annotations
from contextlib import asynccontextmanager
from fastapi import FastAPI,HTTPException
from pydantic import BaseModel,Field
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.concurrency import run_in_threadpool
from agent import ask_agent,get_agent
from retriever import ensure_index
from uuid import uuid4
import logging
import hashlib
import hmac
from config import get_settings
_SECRET=get_settings().session_secret.encode()
def _sign(tid:str)->str:
    return hmac.new(_SECRET,tid.encode(),hashlib.sha256).hexdigest()[:16]
def issue_ticket()->tuple[str,str]:
    tid=uuid4().hex
    return tid,f"{tid}.{_sign(tid)}"
def verify_ticket(ticket:str)->str:
    tid,sep,sig=ticket.rpartition('.')
    if not sep or not tid:
        raise HTTPException(status_code=403,detail="会话凭据无效")
    if not hmac.compare_digest(sig,_sign(tid)):
        raise HTTPException(status_code=403,detail="会话凭据无效")
    return tid
@asynccontextmanager
async def  lifespan(app:FastAPI):
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(name)s %(message)s")
    ensure_index()
    get_agent()
    yield
app=FastAPI(title='知识库助手',docs_url=None,lifespan=lifespan)
@app.get('/docs',include_in_schema=False)
async def custom_swagger_ui_html():
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=app.title + " - Swagger UI",
        swagger_js_url="https://cdn.staticfile.org/swagger-ui/5.11.0/swagger-ui-bundle.js",
        swagger_css_url="https://cdn.staticfile.org/swagger-ui/5.11.0/swagger-ui.css",
    )
class ChatResponse(BaseModel):
    answer:str
    ticket:str
    reason:str
class ChatRequest(BaseModel):
    question:str=Field(min_length=1,description="用户的问题")
    ticket:str|None=Field(default=None,description='会话票据，首次不传，服务端签发')
@app.post('/chat',response_model=ChatResponse)
async def chat_endpoint(request:ChatRequest)->ChatResponse:
    if request.ticket:
        tid=verify_ticket(request.ticket)
        ticket=request.ticket
    else:
        tid,ticket=issue_ticket()
    r=await run_in_threadpool(ask_agent,request.question,tid)
    return ChatResponse(answer=r.answer,reason=r.reason,ticket=ticket)
