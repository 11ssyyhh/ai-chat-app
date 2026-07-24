import os
from chat_db import init_db, create_session, save_message, get_sessions, get_messages, update_session_title, register_user, verify_user, log_usage, get_daily_count
from doc_qa import add_document, search_documents, get_document_list, delete_document
import requests
import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
API_KEY = os.getenv('DEEPSEEK_API_KEY')
BASE_URL = os.getenv('DEEPSEEK_BASE_URL', 'https://api.deepseek.com')
MODEL = os.getenv('DEEPSEEK_MODEL', 'deepseek-chat')
DAILY_LIMIT = int(os.getenv('DAILY_LIMIT', '50'))

st.set_page_config(page_title='My AI Assistant', page_icon='robot', layout='centered')
init_db()

st.title('My AI Assistant')
st.caption('Python + Streamlit + DeepSeek API')

if not API_KEY:
    st.error('No DEEPSEEK_API_KEY found. Check .env file.')
    st.stop()

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)
SYSTEM_PROMPT = 'You are a helpful Chinese AI assistant.'

if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'username' not in st.session_state:
    st.session_state.username = None
if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'session_id' not in st.session_state:
    st.session_state.session_id = None
if 'need_rerun' not in st.session_state:
    st.session_state.need_rerun = False

def search_web(query, max_results=3):
    import re
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml',
        'Accept-Language': 'zh-CN,zh;q=0.9'
    }
    try:
        r = requests.get('https://www.bing.com/search', params={'q': query}, headers=headers, timeout=10)
        r.raise_for_status()
        text = r.text
        items = [x for x in text.split('<li class="b_algo"')][1:max_results+1]
        results = []
        for item in items:
            import re as re2
            texts = re2.findall(r'>([^<]{30,})<', item)
            combined = ' '.join([t.strip() for t in texts if len(t.strip()) > 30])
            if combined:
                results.append(combined[:600])
        return results
    except:
        return []

if st.session_state.get('need_rerun'):
    st.session_state.need_rerun = False
    st.rerun()

if not st.session_state.logged_in:
    st.subheader('Login / Register')
    tab1, tab2 = st.tabs(['Login', 'Register'])
    with tab1:
        with st.form('login_form'):
            login_username = st.text_input('Username')
            login_password = st.text_input('Password', type='password')
            if st.form_submit_button('Login'):
                success, msg = verify_user(login_username, login_password)
                if success:
                    st.session_state.logged_in = True
                    st.session_state.username = login_username
                    st.session_state.need_rerun = True
                else:
                    st.error(msg)
    with tab2:
        with st.form('register_form'):
            reg_username = st.text_input('Username')
            reg_password = st.text_input('Password', type='password')
            reg_confirm = st.text_input('Confirm Password', type='password')
            if st.form_submit_button('Register'):
                if reg_password != reg_confirm:
                    st.error('Passwords do not match')
                elif len(reg_password) < 3:
                    st.error('Password must be at least 3 characters')
                else:
                    success, msg = register_user(reg_username, reg_password)
                    if success:
                        st.success('Registration successful. Please login.')
                    else:
                        st.error(msg)
    st.stop()

with st.sidebar:
    st.write('User: ' + st.session_state.username)
    if st.button('Logout', use_container_width=True):
        st.session_state.logged_in = False
        st.session_state.username = None
        st.session_state.messages = []
        st.session_state.session_id = None
        st.session_state.need_rerun = True
    st.divider()

    # Usage stats
    st.header('Usage Today')
    usage = get_daily_count(st.session_state.username)
    st.write('Calls: ' + str(usage['count']) + ' / ' + str(DAILY_LIMIT))
    st.write('Input tokens: ' + str(usage['input_tokens']))
    st.write('Output tokens: ' + str(usage['output_tokens']))
    if usage['count'] >= DAILY_LIMIT:
        st.warning('Daily limit reached!')
    st.divider()

    # Chat History
    st.header('History')
    sessions = get_sessions()
    for session in sessions:
        sid, title, _ = session
        if st.button(title, key='s' + str(sid), use_container_width=True):
            st.session_state.session_id = sid
            st.session_state.messages = []
            for role, content in get_messages(sid):
                st.session_state.messages.append({'role': role, 'content': content})
            st.session_state.need_rerun = True
    if st.button('New Chat', use_container_width=True):
        st.session_state.session_id = None
        st.session_state.messages = []
        st.session_state.need_rerun = True
    st.divider()

    # Knowledge Base
    st.header('Knowledge Base')
    uploaded_file = st.file_uploader('Upload PDF', type=['pdf'], key='doc_uploader')
    if uploaded_file is not None:
        with st.spinner('Processing document...'):
            chunk_count = add_document(uploaded_file.getvalue(), uploaded_file.name)
        if chunk_count > 0:
            st.success('Document processed: ' + str(chunk_count) + ' chunks')
            st.session_state.need_rerun = True
        else:
            st.warning('Empty document')
    docs = get_document_list()
    if docs:
        for doc_name in docs:
            col1, col2 = st.columns([4, 1])
            with col1:
                st.text(doc_name)
            with col2:
                if st.button('Delete', key='del_' + doc_name):
                    delete_document(doc_name)
                    st.session_state.need_rerun = True
    enable_doc_search = st.checkbox('Use knowledge base', value=True)
    st.divider()

    # Web Search toggle
    enable_web_search = st.checkbox('Web search', value=False, help='Search internet for current info')
    st.divider()

    # Settings
    st.header('Settings')
    st.write('Model: ' + MODEL)
    temperature = st.slider('Temperature', 0.0, 1.5, 0.7, 0.1)
    st.divider()
    st.warning('AI may make mistakes')

# Display chat messages
for message in st.session_state.messages:
    with st.chat_message(message['role']):
        st.markdown(message['content'])

prompt = st.chat_input('Type your question...')
if prompt:
    prompt = prompt.strip()
    if len(prompt) > 4000:
        st.error('Input too long (max 4000 chars)')
        st.stop()

    # Check daily limit
    usage = get_daily_count(st.session_state.username)
    if usage['count'] >= DAILY_LIMIT:
        st.error('Daily usage limit of ' + str(DAILY_LIMIT) + ' calls reached.')
        st.stop()

    if st.session_state.session_id is None:
        st.session_state.session_id = create_session(prompt[:20])
        update_session_title(st.session_state.session_id, prompt[:20])

    st.session_state.messages.append({'role': 'user', 'content': prompt})
    save_message(st.session_state.session_id, 'user', prompt)
    with st.chat_message('user'):
        st.markdown(prompt)

    # Build context
    system_content = SYSTEM_PROMPT

    # Knowledge base
    if enable_doc_search:
        relevant_docs = search_documents(prompt)
        if relevant_docs:
            context = chr(10).join(relevant_docs)
            system_content += chr(10) * 2 + context

    # Web search
    if enable_web_search:
        with st.spinner('Searching the web...'):
            try:
                web_results = search_web(prompt)
                if web_results:
                    system_content += chr(10) * 2 + chr(10).join(web_results)
            except Exception:
                st.warning('Web search failed')

    api_messages = [{'role': 'system', 'content': system_content}] + st.session_state.messages

    with st.chat_message('assistant'):
        try:
            stream = client.chat.completions.create(
                model=MODEL, messages=api_messages, temperature=temperature, stream=True)
            answer = ''
            placeholder = st.empty()

            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    answer += chunk.choices[0].delta.content
                    placeholder.markdown(answer + '▬')

            placeholder.markdown(answer)

            input_tokens = len(system_content + prompt) // 4
            output_tokens = len(answer) // 4
            log_usage(st.session_state.username, st.session_state.session_id, input_tokens, output_tokens)

            if not answer:
                answer = 'No response'
            st.session_state.messages.append({'role': 'assistant', 'content': answer})
            save_message(st.session_state.session_id, 'assistant', answer)
            st.session_state.need_rerun = True

        except Exception as error:
            st.error('API call failed')
            with st.expander('Error details'):
                st.code(str(error))
