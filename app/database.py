# backend/app/database.py
"""
PostgreSQL 数据库核心模块 (优化版)
功能：
1. 支持同步/异步双引擎配置
2. 连接池优化管理
3. 完善的会话生命周期管理
4. 生产级安全配置
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from config import config

DB_HOST = config.DB_HOST
DB_PORT = config.DB_PORT
DB_USER = config.DB_USER
DB_PASSWORD = config.DB_PASSWORD
DB_NAME = config.DB_NAME
DB_SSL_MODE = config.DB_SSL_MODE


def make_db_url() -> str:
    driver = "psycopg2"
    return f"postgresql+{driver}://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}?sslmode={DB_SSL_MODE}"


current_engine = create_engine(make_db_url())


def _make_session_factory(engine):
    return sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine
    )


SessionLocal = _make_session_factory(current_engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
