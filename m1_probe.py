"""
M1 探针：一次跑完三问，同时拿到「耗时」与「工具调用链」。

必须在项目根目录（C:\\Users\\30683\\PyCharmMiscProject）下运行：
    .venv\\Scripts\\python.exe m1_probe.py

说明：
- 本脚本直接调用 agent.py 的 get_agent()，不经过 FastAPI，
  因此测到的是「Agent 内部耗时」，不含 HTTP 与服务器开销。
- 不改动你的 8 个文件，只读它们。
"""

import json
import time

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from agent import get_agent


def probe(question: str, thread_id: str) -> dict:
    agent = get_agent()

    start = time.perf_counter()
    result = agent.invoke(
        {"messages": [HumanMessage(content=question)]},
        config={"configurable": {"thread_id": thread_id}},
    )
    elapsed = time.perf_counter() - start

    print("=" * 66)
    print("问：", question)
    print("耗时：%.2f 秒" % elapsed)

    tool_calls = []
    tool_results = 0

    for msg in result["messages"]:
        # 模型发起工具调用
        if isinstance(msg, AIMessage) and getattr(msg, "tool_calls", None):
            for call in msg.tool_calls:
                tool_calls.append({"name": call.get("name"), "args": call.get("args")})
                print("  -> 调用工具：", call.get("name"), call.get("args"))
        # 工具返回结果
        elif isinstance(msg, ToolMessage):
            tool_results += 1
            preview = str(msg.content).replace("\n", " ")[:160]
            print("  <- 工具返回：", preview, "..." if len(str(msg.content)) > 160 else "")

    answer = result["messages"][-1].content
    print("工具调用次数：", len(tool_calls), "／ 工具返回条数：", tool_results)
    print("回答：", answer)

    if not tool_calls:
        print("  [!] 本次未调用任何工具 —— 回答可能来自模型自身知识，而非知识库")

    return {
        "question": question,
        "elapsed_sec": round(elapsed, 2),
        "tool_calls": tool_calls,
        "tool_result_count": tool_results,
        "answer": answer,
    }


if __name__ == "__main__":
    # 把三行替换成你自己的问题：可答 / 需跨段 / 库里没有
    QUESTIONS = [
        "入职满 3 年的员工，年假有多少天？",
        "入职满 3 年、准备连续休 10 天年假，需要提前几个工作日提交申请？",
        "出差住宿一晚最多能报多少钱？",
    ]

    rows = []
    for i, q in enumerate(QUESTIONS, start=1):
        # 每条用独立 thread_id，避免上一轮的对话记忆影响下一轮
        rows.append(probe(q, thread_id="m1-%d" % i))

    print("=" * 66)
    print("可直接粘贴进《M1_基线记录》的 JSON：")
    print(json.dumps(rows, ensure_ascii=False, indent=2))
