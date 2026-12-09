import threading, time, requests
URL = "http://127.0.0.1:8000/chat"
SLOW = "我8月1日出差垫付了住宿费，发票丢了，今天8月20日，还能报吗？要准备什么材料？"
FAST = "公司报销的基本原则是什么？"
out = {}
def one(q, k):
    t = time.perf_counter(); r = requests.post(URL, json={"question": q}, timeout=60)
    out[k] = (round(time.perf_counter() - t, 2), r.status_code, r.json()["reason"])
ts = threading.Thread(target=one, args=(SLOW, "slow")); tf = threading.Thread(target=one, args=(FAST, "fast"))
ts.start(); time.sleep(0.2); tf.start(); ts.join(); tf.join()
print(out)
