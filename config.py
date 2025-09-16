from pydantic_settings import BaseSettings
from typing import Optional
import os

class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql://codesearch:codesearch_password@localhost:5432/codesearch"
    redis_url: str = "redis://localhost:6379"
    
    # OpenAI Configuration
    openai_api_key: str
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-3.5-turbo"
    embedding_model: str = "text-embedding-ada-002"
    
    # Search Configuration
    max_search_results: int = 50
    rerank_top_k: int = 20
    vector_weight: float = 0.7
    lexical_weight: float = 0.3
    
    # Indexing Configuration
    chunk_size: int = 1000
    chunk_overlap: int = 200
    max_file_size_mb: int = 10
    
    # API Configuration
    api_title: str = "Code Search API"
    api_version: str = "1.0.0"
    debug: bool = False
    
    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()
