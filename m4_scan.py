from retriever import get_vectorstore

EVAL = r'C:\Users\30683\Desktop\大模型学习\评测集_v2_2026-10-20.md'

# ① 一次读完：题面 + 锚点
gold, QUESTIONS, qid = {}, {}, None
for line in open(EVAL, encoding='utf-8'):
    line = line.strip()
    if line.startswith('### '):
        qid = line[4:].split(' · ')[0].strip()
    elif line.startswith('**题**：'):
        QUESTIONS[qid] = line.replace('**题**：', '').strip()
    elif line.startswith('**gold 锚点**：'):
        raw = line.replace('**gold 锚点**：', '')
        gold[qid] = [a.strip() for a in raw.split('｜') if a.strip()]

# ② 锚点 -> 覆盖哪几块（只算一次，后面每题复用）
store = get_vectorstore()
data = store.get(limit=1000)
blocks = list(zip(data['metadatas'], data['documents']))

anchor_blocks = {}
for q, anchors in gold.items():
    anchor_blocks[q] = []
    for a in anchors:
        cov = {m.get('chunk_index') for m, t in blocks if a in t}
        anchor_blocks[q].append((a, cov))

# ③ 扫描
THRESHOLDS = [0.40, 0.45, 0.50, 0.53, 0.56]
for q in ['B1']:
    pairs = store.similarity_search_with_relevance_scores(QUESTIONS[q], k=7)
    scored = [(d.metadata.get('chunk_index'), s) for d, s in pairs]

    for th in THRESHOLDS:
        hit = {c for c, s in scored if s >= th}
        got = sum(1 for a, cov in anchor_blocks[q] if cov & hit)
        print(f"{q}  {th:.2f}  {sorted(hit)}  {got}/{len(anchor_blocks[q])}")
