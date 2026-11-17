import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI,OpenAIEmbeddings
from langchain_core.prompts import ChatPromptTemplate
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
load_dotenv(".env", override=True)
api_key=os.getenv('api_key')
base_url=os.getenv('base_url')
embedding_api_key=os.getenv('embedding_api_key')
embedding_base_url=os.getenv('embedding_base_url')
llm=ChatOpenAI(model='qwen-plus',
               api_key=api_key,
               base_url=base_url)
embedding=OpenAIEmbeddings(model='qwen3.7-text-embedding-flash',
                           api_key=embedding_api_key,
                           base_url=embedding_base_url,
                           check_embedding_ctx_length=False)
text=TextLoader("测试资料.txt",encoding='utf-8')
docs=text.load()
text_splitter=RecursiveCharacterTextSplitter(chunk_size=200,chunk_overlap=50)
splits=text_splitter.split_documents(docs)
vectorstore=Chroma.from_documents(splits,embedding=embedding)
retriever=vectorstore.as_retriever(search_kwargs={"k":2})
template="""请根据以下已知信息回答回答问题，若无法从已知信息中找到答案，则回答“不知道”
已知信息：
{context}
问题：
{question}
"""
prompt=ChatPromptTemplate.from_template(template)
rag_chain=({"context":retriever,"question":RunnablePassthrough()}
| prompt
           | llm
           | StrOutputParser())
def ask_agent(question):
    return rag_chain.invoke(question)

