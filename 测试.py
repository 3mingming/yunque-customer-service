from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from agent import get_agent
from retriever import ensure_index, get_vectorstore

q = "公司报销的基本原则是什么？"
ensure_index()
store = get_vectorstore()

# ① 分数（dist 越小越像，rel 越大越像）
pairs = store.similarity_search_with_relevance_scores(q, k=8)
print("① 分数:", [(round(s, 4), d.page_content[:18]) for d, s in pairs])

# ② 阈值：把连续分数切成二元
kept = [(d, s) for d, s in pairs if s >= 0.5]
print(f"② 过线 {len(kept)} 块:", [round(s, 4) for _, s in kept])

# ③ 工具证据 + ④ 异常单列
try:
    msgs = get_agent().invoke(
        {"messages": [HumanMessage(content=q)]},
        config={"configurable": {"thread_id": "t1"}},
    )["messages"]
    print("③ 模型改写:", [c.get("args") for m in msgs
                        if isinstance(m, AIMessage) for c in (m.tool_calls or [])])
    print("③ 工具返回:", [repr(str(m.content))[:40] for m in msgs
                        if isinstance(m, ToolMessage)])
    print("③ 最终答复:", msgs[-1].content)
except Exception as e:
    print("④ 调用失败:", type(e).__name__, e)
