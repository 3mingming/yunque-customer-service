
import streamlit as st
import requests
from config import get_settings
s=get_settings()
timeout=int(s.budget_seconds)+10
st.title("知识库")
if 'ticket' not in st.session_state:
    st.session_state.ticket=None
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
            payload={'question':prompt}
            if st.session_state.ticket:
                payload['ticket']=st.session_state.ticket
            resp=requests.post('http://127.0.0.1:8000/chat',json=payload,timeout=timeout)
            if resp.status_code==200:
                data=resp.json()
                st.session_state.ticket=data['ticket']
                answer=data['answer']
                st.markdown(answer)
            else:
                answer=f"请求失败，{resp.status_code}"
                st.error(answer)
    st.session_state.messages.append({'role':'assistant','content':answer})
