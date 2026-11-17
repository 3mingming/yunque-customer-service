from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.openapi.docs import get_swagger_ui_html
from rag_agent import ask_agent
app = FastAPI(docs_url=None)  # 👈 禁用默认文档

# 👇 自定义文档路由，换成国内 CDN
@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html():
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=app.title + " - Swagger UI",
        # 换成国内能访问的 staticfile CDN
        swagger_js_url="https://cdn.staticfile.org/swagger-ui/5.11.0/swagger-ui-bundle.js",
        swagger_css_url="https://cdn.staticfile.org/swagger-ui/5.11.0/swagger-ui.css",
    )
class ChatRequest (BaseModel):
    question:str
@app.post("/chat")
async def chat_endpoint(request:ChatRequest):
    answer=ask_agent(request.question)
    return {"answer":answer}