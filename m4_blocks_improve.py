from retriever import get_vectorstore
store=get_vectorstore()
data=store.get(limit=1000)
total=0
for meta,text in zip(data['metadatas'],data['documents']):
    total+=len(text)
    print(f"#{meta.get('chunk_index')},长度={len(text)},{text[:22]}")
    print(f"   尾：{text[-22:]}")
src=open("测试资料_clean.txt",encoding='utf-8').read()
print(f"语料字数={len(src)}  各块合计{total}  差：{total-len(src)}")
for w in ['公文语态','流程闭环','时间节点细化','合规风险提示']:
    print(w,sum(1 for t in data['documents'] if w in t ))
