import os
import json
from typing import List
from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_chroma import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.prompts import PromptTemplate
from langchain_core.documents import Document
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser

EMBEDDING_MODEL = "text-embedding-3-small"
CHROMA_COLLECTION_NAME = "samsara_stories"
CHUNK_SIZE = 512
CHUNK_OVERLAP = 50
TOP_K_RETRIEVAL = 6


load_dotenv()


class RAGChatbot:
    def __init__(self, data_path: str = "customer_data.json"):
        self.data_path = data_path

        # Initializes OpenAI embeddings
        self.embeddings = OpenAIEmbeddings(
            model=EMBEDDING_MODEL, openai_api_key=os.environ.get("OPENAI_API_KEY")
        )

        # Initializes LLM
        self.llm = ChatOpenAI(
            model="gpt-3.5-turbo",
            temperature=0,
            openai_api_key=os.environ.get("OPENAI_API_KEY"),
        )

        # Initializes text splitter for breaking long texts into chunks
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
            length_function=len,
        )

        # Initializes ChromaDB vector store
        self.vectorstore = Chroma(
            collection_name=CHROMA_COLLECTION_NAME,
            embedding_function=self.embeddings,
            persist_directory=None,  # In-memory storage
        )

        # Initializes retrieval chain (will be set up after knowledge base is built)
        self.qa_chain = None

    @property
    def collection(self):
        return self.vectorstore._collection

    # Builds the knowledge base
    # it will read the data from the json file
    # and then split the text into chunks
    # and then add the chunks to the knowledge base in batches
    # and then calls the setup_qa_chain method to set up the QA chain
    def build_knowledge_base(self):

        if not os.path.exists(self.data_path):
            print("Error: data file not found. Run scraper.py first.")
            return

        with open(self.data_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        documents = []
        print("Started building knowledge base")

        for doc_id, story in enumerate(data):

            contextual_text = (
                f"Customer: {story['title']}. "
                f"Full Story Content: {story['text']}"
            )

            chunks = self.text_splitter.split_text(contextual_text)

            # Create Document objects with metadata
            for chunk_idx, chunk_text in enumerate(chunks):
                doc = Document(
                    page_content=chunk_text,
                    metadata={
                        "source": story["title"],
                        "doc_id": doc_id,
                        "chunk_idx": chunk_idx,
                    },
                )
                documents.append(doc)

        if documents:
            # Add documents to vector store in batches to avoid batch size limit
            batch_size = 1000
            total_chunks = len(documents)

            for i in range(0, total_chunks, batch_size):
                batch = documents[i : i + batch_size]
                self.vectorstore.add_documents(batch)

            print(f"Successfully added {len(documents)} chunks to the knowledge base.")

            # Set up the QA chain after documents are added
            self._setup_qa_chain()
        else:
            print("No documents to add to knowledge base.")

        
    

    # Sets up the QA chain, retrieves the most relevant documents, formats them,
    # and then uses the LLM to answer the question
    def _setup_qa_chain(self):
        prompt_template = """You are a helpful assistant answering questions about Samsara's customers based on the provided context.

        Answer the question naturally and conversationally. When providing examples:
        - Vary your response format - don't use the same structure for every example
        - Write naturally, as if explaining to a colleague
        - Always answer in bullet points
        - Focus on the key information without forcing a rigid format
        - If listing multiple examples, present them in different ways
        - Use normal text formatting with proper spacing between words
        - Do not use special characters, markdown formatting, or unusual spacing
        - Write all text as continuous, properly spaced sentences

        CONTEXT:
        {context}

        QUESTION: {question}

        Provide a natural, conversational answer with normal text formatting:"""

        PROMPT = PromptTemplate(
            template=prompt_template, input_variables=["context", "question"]
        )

        # Create retriever
        self.retriever = self.vectorstore.as_retriever(
            search_kwargs={"k": TOP_K_RETRIEVAL}
        )

        # Helper function to format documents with metadata for better context
        def format_docs(docs):
            formatted = []
            for doc in docs:
                content = doc.page_content
                # Apending customer name naturally if not already in content
                if doc.metadata.get("source") and doc.metadata.get("source") not in content[:100]:
                    content = f"Customer: {doc.metadata.get('source')}\n\n{content}"
                formatted.append(content)
            return "\n\n---\n\n".join(formatted)

        # Create custom RAG chain
        def retrieve_context(input_dict):

            question = input_dict["question"]
            docs = self.retriever.invoke(question)
            context = format_docs(docs)
            return {"context": context, "question": question}

        self.qa_chain = (
            RunnablePassthrough()
            | retrieve_context
            | PROMPT
            | self.llm
            | StrOutputParser()
        )

    # Answers the question
    def answer_question(self, query: str) -> str:

        if self.qa_chain is None:
            # If QA chain isn't set up yet, set it up now
            if self.vectorstore._collection.count() == 0:
                return "Knowledge base is empty. Please build the knowledge base first."
            self._setup_qa_chain()

        try:
            # Run the QA chain
            answer = self.qa_chain.invoke({"question": query})
            return answer

        except Exception as e:
            return f"Error occurred: {e}"
