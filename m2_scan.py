"""
M2 扫描：11 题 × 6 阈值 → 一张表，屏幕上只出表，不出正文。

跑法（项目根目录）：
    .venv\\Scripts\\python.exe m2_scan.py

特点：
- 只走检索层，不调 Agent → 11 次 embedding，秒级
- 每个阈值只是对同一批分数做切片，不重复检索
- 完整分数写进带时间戳的 txt，屏幕只留表格
"""

import json
from datetime import datetime
from pathlib import Path

from retriever import ensure_index, get_vectorstore

THRESHOLDS = [0.40, 0.45, 0.50, 0.53, 0.55, 0.60]
TOP_K = 8          # 语料共 8 块，取满 → 阈值是唯一变量

QUESTIONS = [
    ("A2", "可答", "员工申请年假，需要提前多久、去哪里申请？"),
    ("A3", "可答", "公司除了带薪年假之外，还有哪些福利制度？"),
    ("A4", "可答", "公司报销的基本原则是什么？"),
    ("A5", "可答", "公司的报销范围包括哪些？"),
    ("A6", "可答", "公司的报销实操流程是什么？"),
    ("B1", "跨段", "我8月1日出差垫付了一笔住宿费，发票在返程时丢了。今天是8月20日，我还能报吗？要准备什么材料？"),
    ("B2", "跨段", "我入职满3年了，准备今年9月30日离职。年假还剩5天没休，这5天能折成钱吗？按什么算？"),
    ("C1", "无答案", "OA系统提交报销单时，如果发票附件超过了20MB，系统提示上传失败怎么办？"),
    ("C2", "无答案", "公司规定的产假具体是多少天？男员工的陪产假有几天？"),
    ("C3", "无答案", "我下周一要在OA系统提交报销，请问这周五到下周一期间，财务部审核打款的办公时间是几点到几点？"),
    ("C4", "无答案", "报销范围里包括业务招待费，请问如果请客户吃饭，业务招待费最高能报销多少钱额度？"),
]


def dw(s):
    """显示宽度：中文算 2 列"""
    return sum(2 if ord(c) > 0x2E80 else 1 for c in str(s))


def pad(s, n):
    return str(s) + " " * max(0, n - dw(s))


def main():
    ensure_index()
    store = get_vectorstore()

    rows = []
    for qid, kind, q in QUESTIONS:
        pairs = store.similarity_search_with_relevance_scores(q, k=TOP_K)
        scores = [float(s) for _, s in pairs]
        rows.append({
            "id": qid, "kind": kind, "q": q,
            "top": round(scores[0], 4) if scores else 0.0,
            "scores": [round(s, 4) for s in scores],
            "counts": {f"{t:.2f}": sum(1 for s in scores if s >= t) for t in THRESHOLDS},
        })

    # ── 表一：每题在各阈值下过线几块 ────────────────────────────
    head = pad("题号", 6) + pad("类别", 8) + pad("top分", 8)
    head += "".join(pad(f"{t:.2f}", 6) for t in THRESHOLDS)
    print("\n" + head)
    print("-" * dw(head))
    for r in rows:
        line = pad(r["id"], 6) + pad(r["kind"], 8) + pad(f"{r['top']:.4f}", 8)
        line += "".join(pad(r["counts"][f"{t:.2f}"], 6) for t in THRESHOLDS)
        print(line)

    # ── 表二：两类错误 ─────────────────────────────────────────
    answerable = [r for r in rows if r["kind"] in ("可答", "跨段")]
    no_answer = [r for r in rows if r["kind"] == "无答案"]
    print(f"\n汇总（有答案 {len(answerable)} 题 / 无答案 {len(no_answer)} 题）")
    h2 = pad("阈值", 8) + pad("该答没答", 12) + pad("不该答却召回", 14)
    print(h2)
    print("-" * dw(h2))
    for t in THRESHOLDS:
        k = f"{t:.2f}"
        miss = sum(1 for r in answerable if r["counts"][k] == 0)
        false_hit = sum(1 for r in no_answer if r["counts"][k] > 0)
        print(pad(k, 8) + pad(f"{miss}/{len(answerable)}", 12) + pad(f"{false_hit}/{len(no_answer)}", 14))

    # ── 两类题的 top 分区间（看能不能靠阈值分开）──────────────────
    a_tops = [r["top"] for r in answerable]
    n_tops = [r["top"] for r in no_answer]
    print(f"\n有答案题 top 分：{min(a_tops):.4f} – {max(a_tops):.4f}")
    print(f"无答案题 top 分：{min(n_tops):.4f} – {max(n_tops):.4f}")
    if max(n_tops) > min(a_tops):
        print("→ 两区间重叠：单靠阈值分不开，无答案题必须靠判定要点判")
    else:
        print("→ 两区间不重叠：存在一个阈值能完全分开")

    # ── 原始记录（只追加，不覆盖）──────────────────────────────
    out = Path(f"跑分_M2_{datetime.now().strftime('%Y%m%d_%H%M')}.jsonl")
    with out.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"\n完整分数已写入 {out.name}")


if __name__ == "__main__":
    main()
