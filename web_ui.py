import streamlit as st
import requests
st.title('专属知识库')
if 'message' not in st.session_state:
    st.session_state.messages=[]
for msg in st.session_state.messages:
    with st.chat_message(msg['role']):
        st.markdown(msg['content'])

if prompt := st.chat_input("请输入你的问题"):
    with st.chat_message('user'):
        st.markdown(prompt)
    st.session_state.messages.append({'role':'user','content':prompt})
    with st.chat_message("assistant"):
        with st.spinner("正在翻阅知识库"):
            response=requests.post("http://127.0.0.1:8000/chat",json={'question':prompt}).json()
            answer=response['answer']
            st.markdown(answer)
    st.session_state.messages.append({'role':'assistant','content':answer})