from langchain_chroma import Chroma
from langchain_community.embeddings import DashScopeEmbeddings
from typing import List
import os
import pathlib
from config import config
import logging

logger = logging.getLogger(__name__)


class VectorStoreManager:

    def __init__(self):
        self.embeddings = DashScopeEmbeddings(
            model=config.embedding_model,
            dashscope_api_key=config.LLM_API_KEY,
        )
        self.vector_path = str(pathlib.Path(config.VECTOR_STORE_PATH).resolve())
        os.makedirs(self.vector_path, exist_ok=True)

    def create_vector_store(self, texts: List[str]) -> Chroma:

        try:
            clean_texts = [str(t) for t in texts if t is not None and str(t).strip() != ""]
            if not clean_texts:
                raise ValueError("texts is None")

            vectorstore = Chroma.from_texts(
                texts=clean_texts,
                embedding=self.embeddings,
                persist_directory=config.VECTOR_STORE_PATH,
                collection_name=config.COLLECTION_NAME
            )
            return vectorstore
        except Exception as e:
            logger.error(f"Error in create_vector_store: {e}")
            raise

    def load_vector_store(self) -> Chroma:
        if not os.path.exists(config.VECTOR_STORE_PATH):
            raise FileNotFoundError("Vector store not found")

        try:
            vectorstore = Chroma(
                persist_directory=config.VECTOR_STORE_PATH,
                embedding_function=self.embeddings,
                collection_name=config.COLLECTION_NAME
            )
        except Exception as e:
            logger.error(f"Error in load_vector_store: {e}")
            raise
        return vectorstore

    def get_retriever(self, vectorstore: Chroma):
        return vectorstore.as_retriever(search_kwargs=config.SEARCH_KWARGS)

    def query_vector_store(self, query: str, vectorstore: Chroma, k: int = 3) -> List[str]:
        try:
            retriever = self.get_retriever(vectorstore)
            results = retriever.invoke(query)
            return [doc.page_content for doc in results]
        except Exception as e:
            logger.error(f"Error in query_vector_store: {e}")
            raise