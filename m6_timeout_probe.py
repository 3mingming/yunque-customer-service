import time
import tools as tools_mod
import asyncio
import agent as agent_mod
from concurrent.futures import ThreadPoolExecutor
import sys
class SlowRetriever:
    def invoke(self,query):
        time.sleep(30)
        return []
def install_fake():
        tools_mod.get_retriever=lambda:SlowRetriever()
QUESTION="员工申请年假，需要提前多久、去哪里申请？"
TID="m6-timeout"
def ways1():
    # 当前版本已失效：asyncio.run(run()) 缩进错位，被包进 run() 内部，
    # run() 从未被调用，跑方法一只打印标题、不做任何测试。
    # M6 当时的实测结论见 M6_记录_2026-10-29.md §2（停法一：卡住/底层线程仍在跑）。
    print("=====停法一:asynic.wait_for======")
    install_fake()
    async def run():
        loop=asyncio.get_running_loop()
        fut=loop.run_in_executor(None,agent_mod.ask_agent,QUESTION,TID)
        try:
            result=await asyncio.wait_for(fut,timeout=5)
            print("5秒内返回了：",result)
        except asyncio.TimeoutError:
            print("wait_for抛TimeoutError--但注意，线程仍在，timeout(30)",flush=True)
        asyncio.run(run())
        print("run()已返回，当前时间段：",time.strftime('%H:%M:%S'))
        print("wait_for返回后，进程若没有立即退出，就是线程没有被杀死的证据")

def ways2():
    print("=======停法二线程池：future.result(timeout)======")
    install_fake()
    with ThreadPoolExecutor (max_workers=1) as pool:
        fut=pool.submit(agent_mod.ask_agent,QUESTION,TID)
        try:
            result=fut.result(timeout=5)
            print("5秒内返回：",result)
        except Exception as e:
            print("超时，异常类型：",type(e).__name__)
    msgs=agent_mod.get_agent().get_state({'configurable':{'thread_id':TID}}).values.get('messages',[])
    print("超时后会话历史条数:",len(msgs))
    print("(若卡在半截，这里能看到AI已发tool_call，但无ToolMessages返回)")
def ways3():
    print("======停法三:业务层自计时=========")
    install_fake()
    result=agent_mod.ask_agent(QUESTION,TID)
    print("reason:   ", result.reason)
    print("elapsed:  %.2f秒" % result.elapsed)
    print("steps:    ", result.steps)
    print("answer:   ", result.answer)
if __name__=="__main__":
    which=sys.argv[1] if len(sys.argv)>1 else '1'
    if which == '1':
        print("ways1 已失效（见函数内注释），请改用 ways2 或 ways3")
        sys.exit(0)
    {'2':ways2,'3':ways3}[which]()

