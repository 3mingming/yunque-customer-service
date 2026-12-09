import os, sys, time

mode = sys.argv[1] if len(sys.argv) > 1 else "0"
os.environ.setdefault("RETRIEVE_SCORE_THRESHOLD", "0.99" if mode == "2" else "0.45")

import tools as tools_mod
import agent as agent_mod
from config import get_settings

Q = "员工申请年假，需要提前多久、去哪里申请？"


class SlowEmpty:
    def invoke(self, query):
        time.sleep(25); return []


class SlowRaise:
    def invoke(self, query):
        time.sleep(25); raise RuntimeError("boom")


print("threshold =", get_settings().retrieve_score_threshold, "mode =", mode, flush=True)
if mode == "1":
    tools_mod.get_retriever = lambda: SlowEmpty()
elif mode == "3":
    tools_mod.get_retriever = lambda: SlowRaise()

t = time.perf_counter()
r = agent_mod.ask_agent(Q, f"prep-{mode}", budget_seconds=20)
print(f"reason={r.reason} elapsed={r.elapsed:.2f}s steps={r.steps} "
      f"wall={time.perf_counter() - t:.2f}s", flush=True)
os._exit(0)      # 线程池线程非 daemon，不退会等后台 25 秒跑完
