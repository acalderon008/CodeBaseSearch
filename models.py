from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import ARRAY
from pgvector.sqlalchemy import Vector
from datetime import datetime
from typing import Optional, List, Dict, Any

Base = declarative_base()

class Repository(Base):
    __tablename__ = "repositories"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    path = Column(String(500), nullable=False)
    language = Column(String(50), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_indexed_at = Column(DateTime)
    
    # Relationships
    symbols = relationship("CodeSymbol", back_populates="repository", cascade="all, delete-orphan")

class CodeSymbol(Base):
    __tablename__ = "code_symbols"
    
    id = Column(Integer, primary_key=True, index=True)
    repository_id = Column(Integer, ForeignKey("repositories.id"), nullable=False)
    file_path = Column(String(500), nullable=False, index=True)
    symbol_name = Column(String(255), nullable=False, index=True)
    symbol_type = Column(String(50), nullable=False, index=True)
    start_line = Column(Integer, nullable=False)
    end_line = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    summary = Column(Text)
    inputs = Column(JSON)
    outputs = Column(JSON)
    side_effects = Column(JSON)
    complexity_metrics = Column(JSON)
    dependencies = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    repository = relationship("Repository", back_populates="symbols")
    embeddings = relationship("Embedding", back_populates="symbol", cascade="all, delete-orphan")
    caller_relationships = relationship("CallGraph", foreign_keys="CallGraph.caller_symbol_id", back_populates="caller")
    callee_relationships = relationship("CallGraph", foreign_keys="CallGraph.callee_symbol_id", back_populates="callee")

class Embedding(Base):
    __tablename__ = "embeddings"
    
    id = Column(Integer, primary_key=True, index=True)
    symbol_id = Column(Integer, ForeignKey("code_symbols.id"), nullable=False)
    embedding = Column(Vector(1536))  # OpenAI ada-002 dimension
    content_hash = Column(String(64), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    symbol = relationship("CodeSymbol", back_populates="embeddings")

class CallGraph(Base):
    __tablename__ = "call_graph"
    
    id = Column(Integer, primary_key=True, index=True)
    caller_symbol_id = Column(Integer, ForeignKey("code_symbols.id"), nullable=False)
    callee_symbol_id = Column(Integer, ForeignKey("code_symbols.id"), nullable=False)
    call_type = Column(String(50))
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    caller = relationship("CodeSymbol", foreign_keys=[caller_symbol_id], back_populates="caller_relationships")
    callee = relationship("CodeSymbol", foreign_keys=[callee_symbol_id], back_populates="callee_relationships")

class SearchHistory(Base):
    __tablename__ = "search_history"
    
    id = Column(Integer, primary_key=True, index=True)
    query = Column(Text, nullable=False)
    results_count = Column(Integer)
    execution_time_ms = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

# Pydantic models for API
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime

class RepositoryCreate(BaseModel):
    name: str
    path: str
    language: str

class RepositoryResponse(BaseModel):
    id: int
    name: str
    path: str
    language: str
    created_at: datetime
    updated_at: datetime
    last_indexed_at: Optional[datetime]
    
    class Config:
        from_attributes = True

class CodeSymbolCreate(BaseModel):
    repository_id: int
    file_path: str
    symbol_name: str
    symbol_type: str
    start_line: int
    end_line: int
    content: str
    summary: Optional[str] = None
    inputs: Optional[Dict[str, Any]] = None
    outputs: Optional[Dict[str, Any]] = None
    side_effects: Optional[Dict[str, Any]] = None
    complexity_metrics: Optional[Dict[str, Any]] = None
    dependencies: Optional[List[str]] = None

class CodeSymbolResponse(BaseModel):
    id: int
    repository_id: int
    file_path: str
    symbol_name: str
    symbol_type: str
    start_line: int
    end_line: int
    content: str
    summary: Optional[str]
    inputs: Optional[Dict[str, Any]]
    outputs: Optional[Dict[str, Any]]
    side_effects: Optional[Dict[str, Any]]
    complexity_metrics: Optional[Dict[str, Any]]
    dependencies: Optional[List[str]]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class SearchRequest(BaseModel):
    query: str
    repository_ids: Optional[List[int]] = None
    languages: Optional[List[str]] = None
    symbol_types: Optional[List[str]] = None
    file_paths: Optional[List[str]] = None
    limit: int = 20
    include_call_graph: bool = False

class SearchResult(BaseModel):
    symbol: CodeSymbolResponse
    score: float
    match_type: str  # semantic, lexical, hybrid
    highlighted_content: Optional[str] = None
    call_chain: Optional[List[CodeSymbolResponse]] = None

class SearchResponse(BaseModel):
    results: List[SearchResult]
    total_count: int
    execution_time_ms: int
    query: str
