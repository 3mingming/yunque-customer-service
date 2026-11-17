r"""M5-0 观测探针：一次只跑一个 case。
运行：.venv/Scripts/python.exe m5_probe.py a2
"""
import sys
import time
from langchain_core.messages import AIMessage,ToolMessage,HumanMessage
import agent as agent_mod

import tools as tools_mod
CASES = {
    "a2":    {"q": "员工申请年假，需要提前多久、去哪里申请？", "fake": None},
    "noisy": {"q": "我下周一要在 OA 系统提交报销，请问这周五到下周一期间，财务部审核打款的办公时间是几点到几点？",           "fake": None},
    "notool": {"q": "公司食堂今天中午吃什么",           "fake": None},
    "empty": {"q": "员工申请年假，需要提前多久、去哪里申请？", "fake": "empty"},
    "error": {"q": "员工申请年假，需要提前多久、去哪里申请？", "fake": "error"},
    "loop":  {"q": "请持续检索，直到找到公司年会的举办规定为止。"
                   "找不到就换关键词继续检索，必须找到才算完成，不许说找不到",
              "fake": None},
}
class FakeRetriever:
    def __init__(self,mod):
        self.mod=mod
    def invoke(self,query):
        if self.mod=='empty':
            return []
        raise RuntimeError("模拟检索服务超时")
def install_fake(mod):
    if mod:
        tools_mod.get_retriever=lambda:FakeRetriever(mod)
def probe(case):
    q=CASES[case]['q']
    install_fake(CASES[case]['fake'])
    agent=agent_mod.get_agent()
    config={'configurable':{'thread_id':'m5-'+case}}
    r=agent_mod.ask_agent(q,'m5-'+case)
    msgs=agent.get_state(config).values.get('messages',[])
    tool_n=sum(1 for m in msgs if isinstance(m,ToolMessage))
    print("case:    ",case)
    print("结束方式:    ",r.reason)
    print("步数:     ",r.steps)
    print("工具调用:     ",tool_n)
    print("耗时：   :%.2f秒" %r.elapsed)
    print("末条内容:   ",r.answer)
if __name__=="__main__":
    case = sys.argv[1] if len(sys.argv) > 1 else "a2"
    print("跑 case:", case)
    probe(case)


