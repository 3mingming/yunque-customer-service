from langchain_core.messages import AIMessage,ToolMessage,HumanMessage
from retriever import ensure_index,get_vectorstore
from agent import get_agent
q="我入职满 3 年了，准备今年 9 月 30 日离职。年假还剩 5 天没休，这 5 天能折成钱吗？按什么算？"
ensure_index()
store=get_vectorstore()
pairs=store.similarity_search_with_relevance_scores(q,k=8)
print("分数",[(round(s,4),d.page_content) for d,s in pairs])
print("过线的",len([(s,d.page_content) for d,s in pairs if s >=0.5]))
try:
    msgs=get_agent().invoke({'messages':[HumanMessage(content=q)]},
                            config={'configurable':{'thread_id':'t1'}})['messages']
    print("模型的改写",[c.get('args')for m in msgs if isinstance(m,AIMessage) for c in (m.tool_calls or [])])
    print('工具的返回',[repr(str(m.content[:40])) for m in msgs if isinstance(m,ToolMessage)])
    print("最终的答复",msgs[-1].content)
except Exception as e:
    print(type(e).__name__,e)
