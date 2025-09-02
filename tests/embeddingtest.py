from langchain_chroma import Chroma
from langchain_community.embeddings import DashScopeEmbeddings
from typing import List
import os
import pathlib
from config import config
import logging

# 初始化日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

embeddings = DashScopeEmbeddings(
            model=config.embedding_model,
            dashscope_api_key=config.LLM_API_KEY
        )

vector_path = str(pathlib.Path(config.VECTOR_STORE_PATH).resolve())
os.makedirs(vector_path, exist_ok=True)

vectorstore = Chroma(
    collection_name="my_collection",  # 你可以自定义集合名称
    embedding_function=embeddings,
    persist_directory=vector_path
)


# 将一句话转换为嵌入向量并存储到 ChromaDB 中
def embed_and_store_sentence(sentence: str):
    try:
        # 获取句子的嵌入向量
        embedding = embeddings.embed_query(sentence)

        # 将嵌入向量存储到 ChromaDB 中
        ids = [sentence]  # 使用句子本身作为 ID
        metadatas = [{"sentence": sentence}]  # 你可以添加更多元数据
        vectorstore.add_texts(texts=[sentence], embeddings=[embedding], metadatas=metadatas, ids=ids)

        logger.info(f"Successfully embedded and stored the sentence: {sentence}")
    except Exception as e:
        logger.error(f"Failed to embed and store the sentence: {sentence}. Error: {e}")

def query_similar_sentences(query_sentence: str, top_k: int = 5):
    try:
        # 获取查询句子的嵌入向量
        query_embedding = embeddings.embed_query(query_sentence)

        # 在 ChromaDB 中查询最相似的句子
        results = vectorstore.similarity_search_with_score(
            query=query_embedding,
            k=top_k
        )

        # 格式化查询结果
        similar_sentences = []
        for result in results:
            id, score = result
            metadata = vectorstore.get_metadata(id)
            similar_sentences.append({
                "sentence": metadata["sentence"],
                "score": score
            })

        logger.info(f"Successfully queried similar sentences for: {query_sentence}")
        return similar_sentences
    except Exception as e:
        logger.error(f"Failed to query similar sentences for: {query_sentence}. Error: {e}")
        return None


if __name__ == "__main__":
    # 存储测试句子
    sentence = "This is a test sentence for embedding."
    embed_and_store_sentence(sentence)
    print("success")

    # 查询与输入句子最相似的句子
    query_sentence = "This is a similar test sentence."
    similar_sentences = query_similar_sentences(query_sentence)

    if similar_sentences:
        print("Similar sentences:")
        for sentence in similar_sentences:
            print(f"Sentence: {sentence['sentence']}, Score: {sentence['score']}")
    else:
        print("No similar sentences found.")
