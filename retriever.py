

from __future__ import annotations
from functools import lru_cache
from langchain_chroma import Chroma
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.vectorstores import VectorStoreRetriever
from config import get_settings
from llm import get_embedding
# 缓存仅依赖 persist_dir；换索引目录后必须重启进程才生效
@lru_cache
def get_vectorstore()->Chroma:
    s=get_settings()
    return Chroma(collection_name='knowledge_base',
                  embedding_function=get_embedding(),
                  persist_directory=s.persist_dir,
                  collection_configuration={'hnsw':{'space':'cosine'}})
def ensure_index()->None:
    s=get_settings()
    store=get_vectorstore()
    if store.get(limit=1)['ids']:
        return
    docs=TextLoader(s.data_path,encoding='utf-8').load()
    splits=RecursiveCharacterTextSplitter(chunk_size=s.chunk_size,
                                          chunk_overlap=s.chunk_overlap
                                          ).split_documents(docs)
    for i,doc in enumerate(splits):
        doc.metadata['chunk_index']=i
    store.add_documents(splits)



def get_retriever()->VectorStoreRetriever:
    s=get_settings()
    return get_vectorstore().as_retriever(search_type='similarity_score_threshold',search_kwargs={'k':s.retrieve_k,'score_threshold':s.retrieve_score_threshold})

def show_params():
    s=get_settings()
    print(f"persist_dir={s.persist_dir} chunk_size={s.chunk_size} "
          f"chunk_overlap={s.chunk_overlap} k={s.retrieve_k} "
          f"threshold={s.retrieve_score_threshold} 块数={len(get_vectorstore().get(limit=1000)['ids'])}")
