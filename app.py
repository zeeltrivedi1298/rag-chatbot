import streamlit as st
from rag_pipeline import RAGChatbot
import os
from dotenv import load_dotenv

load_dotenv() 
if not os.environ.get("OPENAI_API_KEY"):
    st.error("Missing API Key")
else:
    try:
        @st.cache_resource
        def initialize_chatbot():
            chatbot = RAGChatbot()
            if chatbot.collection.count() == 0:
                 chatbot.build_knowledge_base()
            return chatbot
            
        chatbot = initialize_chatbot()
        
    except Exception as e:
        st.error(f"Failed to initialize chatbot: {e}")
        st.stop()

st.set_page_config(page_title="Samsara RAG Customer Chatbot")
st.title("Samsara's Customer Stories Q&A")
st.markdown(
    "Ask questions about Samsara's customers."
)

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("Tell me something about Samsara's customers."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.spinner("Searching.."):
        response = chatbot.answer_question(prompt)
    
    with st.chat_message("assistant"):
        st.markdown(response)
        
    st.session_state.messages.append({"role": "assistant", "content": response})



#Questions:
    # 1) What are some examples of customers in construction/logistics/education?
    # 2) What kind of ROI have customers seen from Samsara?
    # 3) Which customers switched from a competitor?