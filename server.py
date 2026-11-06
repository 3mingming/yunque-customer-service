from __future__ import annotations
from contextlib import asynccontextmanager
from fastapi import FastAPI
from pydantic import BaseModel,Field
from fastapi.openapi.docs import get_swagger_ui_html
from agent import ask_agent,get_agent
from retriever import ensure_index
from uuid import uuid4
import logging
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
    thread_id:str
    reason:str
class ChatRequest(BaseModel):
    question:str=Field(min_length=1,description="用户的问题")
    thread_id:str|None=Field(default=None,description='会话ID，不传则服务器重建')
@app.post('/chat',response_model=ChatResponse)
async def chat_endpoint(request:ChatRequest)->ChatResponse:
    tid=request.thread_id or uuid4().hex
    r=ask_agent(request.question,tid)
    return ChatResponse(answer=r.answer,reason=r.reason,thread_id=tid)

