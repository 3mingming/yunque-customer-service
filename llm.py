from __future__ import annotations
from functools import lru_cache
from langchain_openai import ChatOpenAI,OpenAIEmbeddings
from config import get_settings
@lru_cache
def get_llm()->ChatOpenAI:
    s=get_settings()
    return ChatOpenAI(model=s.chat_model,api_key=s.api_key,base_url=s.base_url)
@lru_cache
def get_embedding()->OpenAIEmbeddings:
    s=get_settings()
    return OpenAIEmbeddings(model=s.embedding_model,
                            api_key=s.embed_key,
                            base_url=s.embedding_base_url,
                            check_embedding_ctx_length=False)
