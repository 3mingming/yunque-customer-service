from retriever import get_vectorstore

EVAL = r'C:\Users\30683\Desktop\大模型学习\评测集_v2_2026-10-20.md'

# 1. 从评测集把 7 条锚点读出来
gold, qid = {}, None
for line in open(EVAL, encoding='utf-8'):
    line = line.strip()
    if line.startswith('### '):
        qid = line[4:].split(' · ')[0].strip()
    elif line.startswith('**gold 锚点**：'):
        raw = line.replace('**gold 锚点**：', '')
        gold[qid] = [a.strip() for a in raw.split('｜') if a.strip()]

# 2. 读新库的块
data = get_vectorstore().get(limit=1000)
blocks = list(zip(data['metadatas'], data['documents']))

# 3. 每条锚点落在哪块
for q, anchors in gold.items():
    print(f"\n【{q}】")
    for a in anchors:
        hits = [m.get('chunk_index') for m, t in blocks if a in t]
        print(f"  {hits}  {a[:28]}")
