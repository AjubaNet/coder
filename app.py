
import streamlit as st
import requests
import json
import os
from config import CONFIG

# Page setup
st.set_page_config(page_title="Programming Assistant", page_icon="🤖", layout="wide")

# Sidebar settings
st.sidebar.title("⚙️ Settings")
server_url = st.sidebar.text_input("Ollama Server URL", "http://127.0.0.1:11434")

# Fetch available models
@st.cache_data
def get_models(server_url):
    try:
        response = requests.get(f"{server_url}/api/tags")
        if response.status_code == 200:
            data = response.json()
            return [model["name"] for model in data.get("models", [])]
        else:
            return []
    except:
        return []

models = get_models(server_url)
default_model = "mistral" if "mistral" in models else (models[0] if models else None)
model = st.sidebar.selectbox("Select Model", models, index=models.index(default_model) if default_model else 0)

# Sidebar: Prompt Selector
if "selected_prompt" not in st.session_state:
    st.session_state.selected_prompt = "None"
st.sidebar.subheader("Predefined Prompt")
st.session_state.selected_prompt = st.sidebar.selectbox("Choose Prompt", ["None"] + list(CONFIG["prompts"].keys()))

# Sidebar: File Upload
if "uploaded_file" not in st.session_state:
    st.session_state.uploaded_file = None
st.sidebar.subheader("Upload File")
st.session_state.uploaded_file = st.sidebar.file_uploader("Upload a file", type=["py", "txt", "java", "php", "sh", "pl", "tcl", "skl"])

# Sidebar: Server-side File Selector
if "selected_root" not in st.session_state:
    st.session_state.selected_root = "None"
if "selected_server_file" not in st.session_state:
    st.session_state.selected_server_file = "None"

st.sidebar.subheader("Select Server-side File")
st.session_state.selected_root = st.sidebar.selectbox("Root Directory", ["None"] + list(CONFIG["root_dirs"].keys()))
selected_file_list = []
if st.session_state.selected_root != "None":
    root_path = CONFIG["root_dirs"][st.session_state.selected_root]
    try:
        selected_file_list = os.listdir(root_path)
    except Exception:
        selected_file_list = []
st.session_state.selected_server_file = st.sidebar.selectbox("Select File", ["None"] + selected_file_list)

# Clear chat button
if st.sidebar.button("🗑️ Clear Chat"):
    st.session_state.chat_history = []

# Tabs for modular architecture
tab1, tab2 = st.tabs(["💬 Chat Assistant", "📂 Code Scanner"])

# Initialize chat history
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# ------------------- CHAT ASSISTANT TAB -------------------
with tab1:
    st.title("💬 Chat with Ollama")

    # Display chat history
    for msg in st.session_state.chat_history:
        if msg["role"] == "user":
            st.markdown(f"<div style='background-color:#DCF8C6;padding:10px;border-radius:10px;margin:5px;text-align:right'><b>You:</b> {msg['content']}</div>", unsafe_allow_html=True)
        else:
            with st.expander(f"{model} Response", expanded=False):
                st.markdown(msg['content'])
                if "code" in msg:
                    st.code(msg["code"], language="python")

    # Input prompt
    st.subheader("Type your message:")
    custom_prompt = st.text_area("Custom Prompt", "", height=100)

    if st.button("Send"):
        # Build final prompt
        final_prompt = custom_prompt.strip()
        if st.session_state.selected_prompt != "None":
            final_prompt = CONFIG["prompts"][st.session_state.selected_prompt] + "\n\n" + final_prompt

        file_content = ""
        # Handle uploaded file
        if st.session_state.uploaded_file:
            if st.session_state.uploaded_file.size > CONFIG["max_file_size_mb"] * 1024 * 1024:
                st.error("File too large! Limit is 10MB.")
                st.stop()
            file_content = st.session_state.uploaded_file.read().decode("utf-8")

        # Handle server-side file
        if st.session_state.selected_server_file != "None":
            file_path = os.path.join(CONFIG["root_dirs"][st.session_state.selected_root], st.session_state.selected_server_file)
            if os.path.getsize(file_path) > CONFIG["max_file_size_mb"] * 1024 * 1024:
                st.error("File too large! Limit is 10MB.")
                st.stop()
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                file_content = f.read()

        if file_content:
            final_prompt += f"\n\nFile Content:\n{file_content}"

        if not final_prompt.strip():
            st.warning("Please enter a prompt or select a predefined prompt.")
            st.stop()

        # Add user message
        st.session_state.chat_history.append({"role": "user", "content": final_prompt})

        # Prepare payload with multi-turn context
        context = "\n".join([f"{m['role']}: {m['content']}" for m in st.session_state.chat_history])
        payload = {
            "model": model,
            "prompt": context,
            "stream": True
        }

        # Streaming response
        response_container = st.empty()
        full_response = ""

        try:
            with requests.post(f"{server_url}/api/generate", json=payload, stream=True) as r:
                for line in r.iter_lines():
                    if line:
                        try:
                            data = json.loads(line.decode("utf-8"))
                            if data.get("done"):
                                break
                            token = data.get("response", "")
                            full_response += token
                            with response_container.expander(f"{model} Response", expanded=True):
                                st.markdown(full_response)
                        except json.JSONDecodeError:
                            continue
            # Add assistant response to history
            st.session_state.chat_history.append({"role": "assistant", "content": full_response})
        except Exception as e:
            st.error(f"Failed to connect: {e}")

        # Reset sidebar selectors
        st.session_state.selected_prompt = "None"
        st.session_state.uploaded_file = None
        st.session_state.selected_root = "None"
        st.session_state.selected_server_file = "None"

# ------------------- CODE SCANNER TAB -------------------
with tab2:
    st.title("📂 Code Scanner (Coming Soon)")
    st.info("This section will allow scanning server-side libraries, categorizing files by language, and exploring functions with intent summaries.")

