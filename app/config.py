import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


class config:
    DB_HOST = os.getenv("DB_HOST", "localhost")  # 生产环境建议使用内网IP
    DB_PORT = int(os.getenv("DB_PORT", "5432"))  # PostgreSQL默认端口
    DB_USER = os.getenv("DB_USER", "postgres")  # 建议使用专用应用账号
    DB_PASSWORD = os.getenv("DB_PASSWORD", "19980219")  # 应从保密管理服务获取
    DB_NAME = os.getenv("DB_NAME", "rag_system")  # 数据库名
    DB_SSL_MODE = os.getenv("DB_SSL_MODE", "prefer")  # SSL加密模式

    # JWT setting
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "")
    ALGORITHM = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

    # api prefix
    API_V1_STR = os.getenv("API_V1_STR", "")

    # free user limitation
    FREE_USER_DAILY_LIMIT = int(os.getenv("FREE_USER_DAILY_LIMIT", 10))

    # conversation memory
    MAX_CONVERSATION_HISTORY = int(os.getenv("FREE_USER_DAILY_LIMIT", 5))

    # vector storage
    VECTOR_STORE_PATH = "./chroma_db"
    COLLECTION_NAME = "rag_collection"

    # split setting
    CHUNK_SIZE = 1000
    CHUNK_OVERLAP = 200

    # search setting
    SEARCH_KWARGS = {"k": 4}

    # LLM setting
    LLM_API_KEY = os.getenv("LLM_API_KEY" or "")
    model = os.getenv("MODEL", "qwen-max")
    base_url = os.getenv("BASE_URL", "")
    embedding_model = os.getenv("embedding_model","text-embedding-v4")
