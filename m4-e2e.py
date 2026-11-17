from agent import ask_agent
q='我 8 月 1 日出差垫付了一笔住宿费，发票在返程时丢了。今天是 8 月 20 日，我还能报吗？要准备什么材料？'
res=ask_agent(q,thread_id='m4-B1')
print(res)