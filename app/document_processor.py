from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from typing import List
import os
import re
import logging

logger = logging.getLogger(__name__)

class DocumentProcessor:
    def __init__(self, chunk_size=1000, chunk_overlap=200):
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )

    def load_text_file(self, file_path: str) -> List[Document]:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"file {file_path} does not exist")

        loader = TextLoader(file_path, encoding='utf-8')
        documents = loader.load()
        return documents

    def split_documents(self, documents: List[Document]) -> List[str]:
        chunks = []
        for document in documents:
            text = document.page_content
            if not isinstance(text, str):
                raise ValueError("Document content is not a string")
            chunks.extend(self.get_chunk(text))
        return chunks

    def get_chunk(self, text: str, max_token_len: int = 500, cover_content: int = 150) -> List[str]:
        def simple_token_count(current_text: str) -> int:
            return len(current_text) // 4

        chunk_text = []
        curr_len = 0
        curr_chunk = ''

        lines = text.split('\n')
        sentences = []
        for line in lines:
            sentences.append(line)

        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue

            line_len = simple_token_count(sentence)

            if line_len > max_token_len:
                words = sentence.split()
                for word in words:
                    word_len = simple_token_count(word)
                    if curr_len + word_len <= max_token_len:
                        curr_chunk += word + ' '
                        curr_len += word_len + 1
                    else:
                        chunk_text.append(curr_chunk.strip())
                        curr_chunk = curr_chunk[-cover_content:] + word + ' '
                        curr_len = word_len + cover_content
            else:
                if curr_len + line_len <= max_token_len:
                    curr_chunk += sentence + ' '
                    curr_len += line_len + 1
                else:
                    chunk_text.append(curr_chunk.strip())
                    curr_chunk = curr_chunk[-cover_content:] + sentence + ' '
                    curr_len = line_len + cover_content

        if curr_chunk:
            chunk_text.append(curr_chunk.strip())

        return chunk_text
