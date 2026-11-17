"""M4-3 完整扫描：11 题 x 5 档阈值，结果落盘。

跑法（项目根目录）：
    .venv\\Scripts\\python.exe m4_scan_all.py

纪律：
1. 每题只检索一次（k=8），5 档阈值在内存里过滤 —— 只做 11 次 embedding，不做 55 次
2. 结果写带时间戳的新文件，旧文件一律不动
3. 锚点只用于判分，不进入检索链路
4. 无答案题（C1-C4）没有 gold 锚点，只报"命中几块"，不参与锚点覆盖统计
"""

from datetime import datetime

from retriever import get_vectorstore

EVAL = r'C:\Users\30683\Desktop\大模型学习\评测集_v2_2026-10-20.md'
THRESHOLDS = [0.40, 0.45, 0.50, 0.53, 0.56]

# ① 一次读完：题面 + gold 锚点
gold, questions, qid = {}, {}, None
for line in open(EVAL, encoding='utf-8'):
    line = line.strip()
    if line.startswith('### '):
        qid = line[4:].split(' · ')[0].strip()
    elif line.startswith('**题**：'):
        questions[qid] = line.replace('**题**：', '').strip()
    elif line.startswith('**gold 锚点**：'):
        raw = line.replace('**gold 锚点**：', '')
        gold[qid] = [a.strip() for a in raw.split('｜') if a.strip()]

# ② 锚点 -> 覆盖哪几块（只算一次，每题复用）
store = get_vectorstore()
data = store.get(limit=1000)
blocks = list(zip(data['metadatas'], data['documents']))

anchor_blocks = {}
for q, anchors in gold.items():
    anchor_blocks[q] = []
    for a in anchors:
        cov = {m.get('chunk_index') for m, t in blocks if a in t}
        anchor_blocks[q].append((a, cov))

out = []
out.append(f"# M4-3 扫描跑分  {datetime.now():%Y-%m-%d %H:%M}")
out.append(f"# 库：{len(data['ids'])} 块  阈值档：{THRESHOLDS}  k=8（一次检索，内存多档过滤）")
out.append("")
out.append("## 一、锚点覆盖表（阈值 / 命中块 / 锚点命中数）")
SCORED = {}
for q in questions:
    pairs = store.similarity_search_with_relevance_scores(questions[q], k=8)
    scored = [(d.metadata.get('chunk_index'), s) for d, s in pairs]
    SCORED[q] = scored
    out.append("")
    out.append(f"【{q}】{questions[q]}")
    out.append("  分数：" + "  ".join(f"#{c}={s:.4f}" for c, s in scored))
    for th in THRESHOLDS:
        hit = {c for c, s in scored if s >= th}
        if q in anchor_blocks:
            got = sum(1 for a, cov in anchor_blocks[q] if cov & hit)
            out.append(f"  {th:.2f}  命中{sorted(hit)}  锚点 {got}/{len(anchor_blocks[q])}")
        else:
            out.append(f"  {th:.2f}  命中{sorted(hit)}  锚点 —（无答案题，不填）")

out.append("")
out.append("## 二、汇总（每题在各档下锚点是否全中）")
head = "题号  " + "  ".join(f"{th:.2f}" for th in THRESHOLDS)
out.append(head)
for q in questions:
    cells = []
    for th in THRESHOLDS:
        if q in anchor_blocks:
            hit = {c for c, s in SCORED[q] if s >= th}
            got = sum(1 for a, cov in anchor_blocks[q] if cov & hit)
            cells.append(f"{got}/{len(anchor_blocks[q])}")
        else:
            cells.append("--")
    out.append(f"{q:<5} " + "  ".join(f"{c:>5}" for c in cells))

text = "\n".join(out)
print(text)
path = f"跑分_M4_{datetime.now():%Y%m%d_%H%M}.txt"
open(path, 'w', encoding='utf-8').write(text + "\n")
print(f"\n[已落盘] {path}")
