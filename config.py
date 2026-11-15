from __future__ import annotations
from functools import lru_cache
from pydantic_settings import BaseSettings,SettingsConfigDict
class Settings(BaseSettings):
    model_config=SettingsConfigDict(env_file='.env', encoding='utf-8', extra='ignore')
    chat_model:str='qwen-plus'
    api_key:str
    base_url:str
    embedding_model:str='qwen3.7-text-embedding-flash'
    embedding_api_key:str
    embedding_base_url:str
    data_path:str="测试资料_clean.txt"
    persist_dir:str='.chroma_m3'
    eval_path:str='评测集_v2_2026-10-20.md'
    chunk_size:int=300
    chunk_overlap:int=50
    retrieve_k:int=4
    retrieve_score_threshold:float=0.45
    session_secret:str
    budget_seconds:float=20
    @property
    def embed_key(self)->str:
        return self.embedding_api_key or self.api_key

def get_settings()->Settings:
    return Settings()

