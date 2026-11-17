from retriever import get_vectorstore,get_retriever,show_params
from config import get_settings
q='我8月1日出差垫付了一笔住宿费，发票在返程时丢了。今天是8月20日，我还能报吗？要准备什么材料？'
show_params()
print("-------全部分数-------")
for d,s in get_vectorstore().similarity_search_with_relevance_scores(q,k=8):
    print(round(s,4),d.metadata['chunk_index'])
print("------过滤之后-------")
docs=get_retriever().invoke(q)
print(len(docs),[d.metadata['chunk_index'] for d in docs])
print(get_settings() is get_settings())
print(get_retriever() is get_retriever())