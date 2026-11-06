import uuid
import streamlit as st
import requests
from config import get_settings
s=get_settings()
timeout=int(s.budget_seconds)+10
st.title("知识库")
if 'thread_id' not in st.session_state:
    st.session_state.thread_id=uuid.uuid4()
if 'messages' not in st.session_state:
    st.session_state.messages=[]
for msg in st.session_state.messages:
    with st.chat_message(msg['role']):
        st.markdown(msg['content'])
if prompt :=st.chat_input("请输入你的问题"):
    st.session_state.messages.append({'role':'user','content':prompt})
    with st.chat_message('user'):
        st.markdown(prompt)
    with st.chat_message('assistant'):
        with st.spinner("正在翻阅知识库"):
            resp=requests.post('http://127.0.0.1:8000/chat',
                               json={'question':prompt,'thread_id':str(st.session_state.thread_id)},
                               timeout=timeout)
            answer=resp.json()['answer']
            st.markdown(answer)
    st.session_state.messages.append({'role':'assistant','content':answer})
