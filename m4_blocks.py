from retriever import get_vectorstore
store=get_vectorstore()
data=store.get(limit=1000)
for meta,text in zip(data['metadatas'],data['documents']):
    print(f"#{meta.get('chunk_index')},长度={len(text)},{text[:40]}")
    