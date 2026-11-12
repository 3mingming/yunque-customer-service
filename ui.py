
import streamlit as st
import requests
from config import get_settings
s=get_settings()
timeout=int(s.budget_seconds)+10
REASON_TEXT={'recursion':'检索轮次达到上限(recursion_limit=10)，问题可能过大，建议拆分之后，再问答',
             'empty':'知识库未检索到相关知识，本次回答没有依据',
             'error':'服务器内部异常，本次回答不可用',
             'timeout':'超出时间预算(budget_seconds)，结果可能不完整',
             'noanswer':'模型没有生成有效的内容'}
st.title("知识库")
if 'ticket' not in st.session_state:
    st.session_state.ticket=None
if 'messages' not in st.session_state:
    st.session_state.messages=[]
for msg in st.session_state.messages:
    with st.chat_message(msg['role']):
        st.markdown(msg['content'])
if prompt :=st.chat_input("请输入你的问题"):
    st.session_state.messages.append({"role":'user','content':prompt})
    with st.chat_message('user'):
        st.markdown(prompt)
    with st.chat_message('assistant'):
        with st.spinner("正在翻阅知识库"):
            payload={'question':prompt}
            if st.session_state.ticket:
                payload['ticket']=st.session_state.ticket
            try:
                resp=requests.post('http://127.0.0.1:8000/chat',json=payload,timeout=timeout)
            except requests.exceptions.ConnectionError:
                resp=None
                answer='服务未启动或者连接失败，请先在另一个终端运行:uvicorn server:app--port 8000'
                st.error(answer)
            except requests.exceptions.Timeout:
                resp=None
                answer=f"请求超时(前端等待{timeout}秒），服务可能仍在处理"
                st.error(answer)
            except requests.exceptions.RequestException as e:
                resp=None
                answer=f"请求异常:{type(e).__name__}"
                st.error(answer)
            if resp is not None:
                if resp.status_code==200:
                    data=resp.json()
                    st.session_state.ticket=data['ticket']
                    reason=data.get('reason','unknown')
                    answer=data['answer']
                    if reason!='normal':
                        st.warning(REASON_TEXT.get(reason,f'未预期状态：{reason}'))
                    st.markdown(answer)
                elif resp.status_code==403:
                    st.session_state.ticket=None
                    answer="会话凭据无效，已重置会话，请重新提问"
                    st.error(answer)
                else:
                    answer=f"请求失败，HTTP{resp.status_code}"
                    st.error(answer)
    st.session_state.messages.append({'role':'assistant',"content":answer})