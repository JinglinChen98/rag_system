from langchain_community.chat_models import ChatTongyi
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain.chains import create_retrieval_chain
from langchain.chains.combine_documents import create_stuff_documents_chain
from langchain_core.runnables import RunnablePassthrough
from typing import Dict, Any
from config import config
import os


class RAGChainBuilder:

    def __init__(self):
        self.llm = ChatTongyi(
            model=config.model,
            dashscope_api_key=config.LLM_API_KEY
        )

    def create_prompt_template(self) -> ChatPromptTemplate:
        return ChatPromptTemplate.from_messages([
            ("system", """You are a helpful AI assistant. Please answer the question based on the context provided.
                Context:
                {context}

            Answer the user's question based on the context above. If the context does not contain relevant information, honestly reply with "I don't know."
            Do not fabricate information. Keep the answer concise and accurate."""),
            ("user", "{input}")
        ])

    def create_rag_chain(self, retriever) -> Any:
        prompt = self.create_prompt_template()

        rag_chain = (
                {"context": retriever | self._format_docs, "input": RunnablePassthrough()}
                | prompt
                | self.llm
                | StrOutputParser()
        )

        return rag_chain

    def create_retrieval_chain(self, retriever) -> Any:
        prompt = self.create_prompt_template()
        combine_docs_chain = create_stuff_documents_chain(self.llm, prompt)
        retrieval_chain = create_retrieval_chain(retriever, combine_docs_chain)
        return retrieval_chain

    def _format_docs(self, docs):
        return "\n\n".join(doc.page_content for doc in docs)

    def invoke_rag_chain(self, rag_chain, query: str, context: str = "") -> Dict[str, Any]:
        if hasattr(rag_chain, 'invoke'):
            return rag_chain.invoke(query)
        else:
            return rag_chain.invoke({"input": query})
        
class ConversationChainBuilder:

    def __init__(self):
        self.llm = ChatTongyi(
            model=config.model,
            dashscope_api_key=config.LLM_API_KEY
        )

    def create_prompt_template(self) -> ChatPromptTemplate:
        return ChatPromptTemplate.from_messages([
            ("system", """You are a helpful AI assistant. Please answer the user's question based on the context provided.
                If the context does not contain relevant information, honestly reply with "I don't know."
                Do not fabricate information. Keep the answer concise and accurate."""),
            ("user", "{input}")
        ])

    def create_conversation_chain(self) -> Any:
        prompt = self.create_prompt_template()
        conversation_chain = (
            {"input": RunnablePassthrough()}
            | prompt
            | self.llm
            | StrOutputParser()
        )
        return conversation_chain

    def invoke_conversation_chain(self, conversation_chain, query: str) -> Dict[str, Any]:
        if hasattr(conversation_chain, 'invoke'):
            return conversation_chain.invoke(query)
        else:
            return conversation_chain.invoke({"input": query})
        
