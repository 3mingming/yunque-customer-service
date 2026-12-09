from __future__ import annotations
from functools import lru_cache
from langchain_core.messages import HumanMessage,AIMessage
from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.errors import GraphRecursionError
import time
from concurrent.futures import ThreadPoolExecutor,TimeoutError as FutureTimeout
from llm import get_llm
from tools import search_knowledge_base,EmptyResultError
from dataclasses import dataclass
import logging
from config import get_settings
logger=logging.getLogger(__name__)
SYSTEM_PROMPT="""
你是公司的知识库助手，
-涉及制度，福利，流程等问题时，必须调用工具search_knowledge_base检索
-只依据检索到的片段作答，片段中没有的，一律回答不知道，不准用你已有的的知识去补充
-每条结论后面必须标注依据，格式为[文件名#段号]，标签照抄片段开头那一行，例如[测试资料.txt#3]
-一条结论如果标不出标签，就不要写这条结论
-用简体中文，简单，准确
--检索到的片段如果无法回答用户的问题，直接回答"知识库中未检索到相关内容，无法回答（我只依据检索到的片段作答）"，不要反复更换关键词重复检索

"""
@lru_cache
def get_agent():
    return create_agent(model=get_llm(),
                        tools=[search_knowledge_base],
                        system_prompt=SYSTEM_PROMPT,
    checkpointer=InMemorySaver())
@dataclass
class AgentResult:
    answer:str
    reason:str
    elapsed:float
    steps:int
def _count_steps(messages:list):
    return sum(1 for m in messages if isinstance(m,AIMessage))

_EXECUTOR=ThreadPoolExecutor(max_workers=4,thread_name_prefix='ask-agent')
def _invoke(question:str,thread_id:str):
    return get_agent().invoke({'messages':[HumanMessage(content=question)]},
                              config={"configurable":{'thread_id':thread_id},'recursion_limit':10})
def _msgs(thread_id:str):
    try:
        state=get_agent().get_state(config={"configurable":{'thread_id':thread_id}})
        return state.values.get('messages',[]) if state else []
    except Exception as e:
        logger.warning('state_unreadable|thread_id=%s,type=%s',thread_id,type(e).__name__)
        return []
def _timeout(thread_id:str,elapsed:float,budget_seconds:float,msgs:list):
    logger.warning("timeout|thread_id=%s,elapsed=%.2fs,budget=%.1fs",thread_id,elapsed,budget_seconds)
    return AgentResult(answer='抱歉查询超时，请拆分问题之后重试',reason='timeout',elapsed=elapsed,steps=_count_steps(msgs))
def ask_agent(question: str, thread_id: str, budget_seconds=None) -> AgentResult:
    if budget_seconds is None:
        budget_seconds = get_settings().budget_seconds

    start = time.perf_counter()
    future = _EXECUTOR.submit(_invoke, question, thread_id)
    try:
        result = future.result(timeout=budget_seconds)      # 真墙钟；到点抛，但不杀线程
    except FutureTimeout:
        elapsed = time.perf_counter() - start
        return _timeout(thread_id, elapsed, budget_seconds, _msgs(thread_id))
    except GraphRecursionError:
        elapsed = time.perf_counter() - start
        msgs = _msgs(thread_id)
        if elapsed > budget_seconds:
            return _timeout(thread_id, elapsed, budget_seconds, msgs)
        logger.warning("recursion|thread_id=%s,elapsed=%.2fs,steps=%d",
                       thread_id, elapsed, _count_steps(msgs))
        return AgentResult(answer="抱歉，目标问题范围过大，未及时搜索完相关资料，请及时拆分问题",
                           reason="recursion", elapsed=elapsed, steps=_count_steps(msgs))
    except EmptyResultError:
        elapsed = time.perf_counter() - start
        msgs = _msgs(thread_id)
        if elapsed > budget_seconds:
            return _timeout(thread_id, elapsed, budget_seconds, msgs)
        logger.info("empty|thread_id=%s,elapsed=%.2fs,steps=%d",
                    thread_id, elapsed, _count_steps(msgs))
        return AgentResult(answer="知识库中未检索到相关内容，无法回答该问题"
                                  "（我只依据检索到的制度、流程等片段作答）",
                           reason="empty", elapsed=elapsed, steps=_count_steps(msgs))
    except Exception as e:
        elapsed = time.perf_counter() - start
        msgs = _msgs(thread_id)
        if elapsed > budget_seconds:
            return _timeout(thread_id, elapsed, budget_seconds, msgs)
        logger.error("error|thread_id=%s,type=%s,elapsed=%.2fs",
                     thread_id, type(e).__name__, elapsed)
        return AgentResult(answer="抱歉系统出现故障，请稍后再试",
                           reason="error", elapsed=elapsed, steps=_count_steps(msgs))

    elapsed = time.perf_counter() - start
    messages = result.get("messages") or []
    if elapsed > budget_seconds:                            # 与旧口径一致：压线算超时
        return _timeout(thread_id, elapsed, budget_seconds, messages)

    steps = _count_steps(messages)
    content = messages[-1].content if messages else None
    if not isinstance(content, str) or not content.strip():
        logger.info("noanswer|thread_id=%s,elapsed=%.2fs,steps=%d", thread_id, elapsed, steps)
        return AgentResult(answer="未能生成答案，请稍后再试",
                           reason="noanswer", elapsed=elapsed, steps=steps)
    logger.info("normal|thread_id=%s,elapsed=%.2fs,steps=%d", thread_id, elapsed, steps)
    return AgentResult(answer=content, reason="normal", elapsed=elapsed, steps=steps)

