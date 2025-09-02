import logging
from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from typing import List, Optional
import uuid
import os
from datetime import datetime
import uvicorn
from schemas import UserCreate, UserResponse, UserLogin, Token, ChatRequest, ChatResponse, DocumentUploadResponse, ConversationResponse, ConversationDetailResponse
import model
from datetime import timedelta

from database import current_engine, get_db
from model import Base, Role

from security import get_current_user, verify_password, get_password_hash, create_access_token, require_role, \
    check_rate_limit
from document_processor import DocumentProcessor
from embedding import VectorStoreManager
from rag_chain import RAGChainBuilder, ConversationChainBuilder
from memory_manage import MemoryManager
from config import config

# 创建数据库表
Base.metadata.create_all(bind=current_engine)

app = FastAPI(title="RAG system", description="")

# 初始化组件
doc_processor = DocumentProcessor()
vector_manager = VectorStoreManager()
rag_builder = RAGChainBuilder()

def init_roles(db: Session):
    roles = ["user", "admin"]
    for role_name in roles:
        existing = db.query(model.Role).filter(model.Role.name == role_name).first()
        if not existing:
            db.add(model.Role(name=role_name))
    db.commit()


@app.on_event("startup")
def startup_event():
    db = next(get_db())
    init_roles(db)
    db.close()

@app.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(user: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(model.User).filter(
        (model.User.username == user.username) |
        (model.User.email == user.email)
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="username or mail is already taken"
        )

    hashed_password = get_password_hash(user.password)
    db_user = model.User(
        username=user.username,
        email=user.email,
        hashed_password=hashed_password,
        is_subscribed=True,
    )

    try:
        db.add(db_user)
        db.flush()

        user_role = db.query(model.Role).filter(model.Role.name == "user").first()
        if user_role:
            db_user.roles.append(user_role)

        db.commit()
        db.refresh(db_user)
        return db_user
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="user creation failed"
        )


@app.post("/login", response_model=Token)
def login(login_data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(model.User).filter(model.User.username == login_data.username).first()
    if not user or not verify_password(login_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="username or password is incorrect",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token_expires = timedelta(minutes=config.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username},
        expires_delta=access_token_expires
    )

    return {"access_token": access_token, "token_type": "bearer"}


@app.post("/chat", response_model=ChatResponse)
def chat_with_rag(
        chat_request: ChatRequest,
        current_user: model.User = Depends(require_role(["user", "admin"])),
        db: Session = Depends(get_db)
):
    
    check_rate_limit(current_user, db)

    # 初始化记忆管理器
    memory_manager = MemoryManager(db)

    # 获取或创建会话ID
    session_id = chat_request.session_id or str(uuid.uuid4())

    try:
        #加载向量存储
        vectorstore = vector_manager.load_vector_store()
        retriever = vector_manager.get_retriever(vectorstore)

        #创建RAG链
        rag_chain = rag_builder.create_rag_chain(retriever)

        #检索相关文档
        relevant_docs = vector_manager.query_vector_store(chat_request.message, vectorstore)
        context = "\n".join(relevant_docs)

        #生成回答
        result = rag_builder.invoke_rag_chain(rag_chain, chat_request.message, context)
        # conversation_builder = ConversationChainBuilder()
        # conversation_chain = conversation_builder.create_conversation_chain()
        #
        # # 生成回答
        # result = conversation_builder.invoke_conversation_chain(conversation_chain, chat_request.message)

        # 保存对话历史
        memory_manager.save_message(session_id, "user", chat_request.message, current_user.id)
        memory_manager.save_message(session_id, "assistant", result, current_user.id)

        return ChatResponse(response=result, session_id=session_id)

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"chat_error: {str(e)}"
        )


@app.post("/upload-document", response_model=DocumentUploadResponse)
def upload_document(
        file: UploadFile = File(...),
        current_user: model.User = Depends(require_role(["user", "admin"])),
        db: Session = Depends(get_db)
):

    logging.info(f"user {current_user.username} start uploading {file.filename}")
    #print(current_user.id, current_user.is_subscribed, current_user.roles)
    if not current_user.is_subscribed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only subscribed users can upload documents"
        )

    file_type = file.filename.split('.')[-1].lower()
    if file_type not in ['txt', 'pdf']:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only txt and pdf files are supported"
        )

    upload_dir = "uploads"
    os.makedirs(upload_dir, exist_ok=True)
    file_path = os.path.join(upload_dir, f"{current_user.id}_{file.filename}")

    with open(file_path, "wb") as buffer:
        content = file.file.read()
        buffer.write(content)

    db_document = model.Document(
        user_id=current_user.id,
        filename=file.filename,
        file_path=file_path,
        file_type=file_type,
        file_size=len(content),
        processed=False
    )

    db.add(db_document)
    db.commit()
    db.refresh(db_document)
    print("success")

    try:
        documents = doc_processor.load_text_file(file_path)
        if not documents:
            raise ValueError("Document content is empty")

        chunks = doc_processor.split_documents(documents)
        print(chunks)

        vector_manager.create_vector_store(chunks)
        print("success")

        db_document.processed = True
        db.commit()

        logging.info(f"Document {file.filename} has been written to the vector store")

    except Exception as e:
        logging.error(f"Document processing failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Document processing failed: {str(e)}"
        )

    return db_document


@app.get("/conversations", response_model=List[ConversationResponse])
def get_user_conversations(
        current_user: model.User = Depends(get_current_user),
        db: Session = Depends(get_db)
):
    """获取用户的所有对话"""
    conversations = db.query(model.Conversation).filter(
        model.Conversation.user_id == current_user.id
    ).order_by(model.Conversation.updated_at.desc()).all()

    result = []
    for conv in conversations:
        message_count = db.query(model.Message).filter(
            model.Message.conversation_id == conv.id
        ).count()

        result.append({
            "id": conv.id,
            "session_id": conv.session_id,
            "title": conv.title,
            "created_at": conv.created_at,
            "updated_at": conv.updated_at,
            "message_count": message_count
        })

    return result


@app.get("/conversations/{session_id}", response_model=ConversationDetailResponse)
def get_conversation_detail(
        session_id: str,
        current_user: model.User = Depends(get_current_user),
        db: Session = Depends(get_db)
):
    """获取特定对话的详细信息"""
    conversation = db.query(model.Conversation).filter(
        model.Conversation.session_id == session_id,
        model.Conversation.user_id == current_user.id
    ).first()

    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="对话不存在"
        )

    messages = db.query(model.Message).filter(
        model.Message.conversation_id == conversation.id
    ).order_by(model.Message.created_at).all()

    return {
        "id": conversation.id,
        "session_id": conversation.session_id,
        "title": conversation.title,
        "created_at": conversation.created_at,
        "updated_at": conversation.updated_at,
        "messages": messages
    }


@app.get("/users/me", response_model=UserResponse)
def get_current_user_info(current_user: model.User = Depends(get_current_user)):
    """获取当前用户信息"""
    return current_user


@app.get("/admin/stats")
def get_system_stats(
        current_user: model.User = Depends(require_role(["admin"])),
        db: Session = Depends(get_db)
):
    user_count = db.query(model.User).count()
    conversation_count = db.query(model.Conversation).count()
    message_count = db.query(model.Message).count()
    document_count = db.query(model.Document).count()

    return {
        "user_count": user_count,
        "conversation_count": conversation_count,
        "message_count": message_count,
        "document_count": document_count
    }


@app.get("/")
def root():
    return {"message": "API list"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)