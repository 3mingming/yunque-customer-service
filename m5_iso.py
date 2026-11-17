import asyncio
from agent import ask_agent,get_agent
from server import chat_endpoint,ChatRequest
from langchain_core.messages import HumanMessage



def msgs(tid):
    g=get_agent()
    return g.get_state({'configurable':{'thread_id':tid}}).values.get('messages',[])

def test_isolation():
    ask_agent("员工申请年假需要提前多久？","iso-a")
    ask_agent("报销流程是什么？","iso-b")
    for tid in ("iso-a","iso-b"):
        ms=msgs(tid)
        hs=[m.content for m in ms if isinstance(m,HumanMessage)]
        print(tid,"用户说过:",hs,"总条数:",len(ms))


async def test_default():
    r1=await chat_endpoint(ChatRequest(question="年假提前几天申请？"))
    r2=await chat_endpoint(ChatRequest(question="报销要几天到账？"))
    print("第1次 thread_id:",r1.thread_id)
    print("第2次 thread_id:",r2.thread_id)
    print("两次不同:",r1.thread_id!=r2.thread_id)

test_isolation()
asyncio.run(test_default())
