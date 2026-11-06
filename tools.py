from __future__ import annotations
from langchain_core.tools import tool
from retriever import ensure_index,get_retriever
from pathlib import Path
class EmptyResultError(Exception):
    "检索无命中（知识库中没有相关内容）"
def format_doc(doc):
    src=Path(doc.metadata.get('source','')).name
    idx=doc.metadata.get('chunk_index')
    return f"[{src}#{idx}]\n{doc.page_content}"

@tool
def search_knowledge_base(query:str)->str:
    """
    检索公司内部知识库（制度，流程，福利等）
    当用户询问公司内部年假，报销等调用此工具
    Args:

        query:str
    Returns:
        最相干的若干资料片段，无命中则返回提示词。
    """

    ensure_index()
    docs=get_retriever().invoke(query)
    


    if not docs:
        raise EmptyResultError("无命中")
    return '\n\n'.join(format_doc(d) for d in docs)
