# RAG system
1. A simple RAG system based on langchain framework, featuring user management, conversation management, document uploading 
and processing, vector storage management, etc. The project uses FastAPI as the backend framework, SQLAlchemy as the ORM tool.


2. Project Architecture Diagram
![image](./whiteboard_exported_image.jpg)


3. core module introduction

```text
(1) model.py:
Defines database models, including users, roles, permissions, conversations, messages, documents, and document chunks tables.
Implemented using SQLAlchemy ORM.
(2) rag_chain.py:
Implements the construction of the RAG chain, including the creation of prompt templates and invocation of the RAG chain.
Implemented using the LangChain library.
(3) schemas.py:
Defines Pydantic models for data validation and serialization.
(4) security.py:
Implements user authentication and authorization, including password hashing, JWT generation and verification, role checking, and rate limiting.
(5) app.py:
The main entry point of the FastAPI application, defining all API routes and logic.
Includes user registration, login, chatting, document uploading, conversation management, and system statistics.
(6) config.py:
Configuration file containing database connection information, JWT settings, RAG parameters, etc.
(7) database.py:
Database connection and session management, implemented using SQLAlchemy.
(8) document_processor.py:
Document processing logic, including document loading and splitting.
(9) embedding.py:
Vector storage management, including vector embedding and creation/loading of vector storage.
(10) memory_manage.py:
Conversation memory management, including conversation history retrieval and message saving.
```

4. start
```shell
pip install -r requirements.txt
python app.py
```