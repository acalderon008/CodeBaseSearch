import os
import hashlib
import asyncio
from pathlib import Path
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
import logging

from models import Repository, CodeSymbol, Embedding, CallGraph
from services.code_parser import CodeParser
from services.openai_service import OpenAIService

logger = logging.getLogger(__name__)

class IndexingService:
    def __init__(self, openai_service: OpenAIService):
        self.openai_service = openai_service
        self.parser = CodeParser()
        self.batch_size = 10
    
    async def index_repository(self, db: Session, repository_id: int, force_reindex: bool = False):
        """Index a repository"""
        try:
            repository = db.query(Repository).filter(Repository.id == repository_id).first()
            if not repository:
                raise ValueError(f"Repository {repository_id} not found")
            
            logger.info(f"Starting indexing of repository: {repository.name}")
            
            # Get all files in the repository
            files = self._get_files_to_index(repository.path, repository.language)
            
            # Process files in batches
            for i in range(0, len(files), self.batch_size):
                batch = files[i:i + self.batch_size]
                await self._process_file_batch(db, repository, batch)
            
            # Update repository last_indexed_at
            repository.last_indexed_at = db.query(Repository).filter(Repository.id == repository_id).first().last_indexed_at
            db.commit()
            
            logger.info(f"Completed indexing of repository: {repository.name}")
            
        except Exception as e:
            logger.error(f"Error indexing repository {repository_id}: {e}")
            raise
    
    def _get_files_to_index(self, repo_path: str, language: str) -> List[str]:
        """Get list of files to index"""
        files = []
        repo_path = Path(repo_path)
        
        if not repo_path.exists():
            logger.error(f"Repository path does not exist: {repo_path}")
            return files
        
        # Define file extensions for each language
        extensions = {
            'python': ['.py'],
            'javascript': ['.js', '.jsx'],
            'typescript': ['.ts', '.tsx'],
            'java': ['.java'],
            'cpp': ['.cpp', '.cc', '.cxx', '.hpp', '.h'],
            'go': ['.go'],
            'rust': ['.rs']
        }
        
        lang_extensions = extensions.get(language, [])
        
        for ext in lang_extensions:
            files.extend(repo_path.rglob(f"*{ext}"))
        
        # Filter out common directories to ignore
        ignore_dirs = {'.git', '__pycache__', 'node_modules', '.venv', 'venv', 'target', 'build', 'dist'}
        files = [f for f in files if not any(part in ignore_dirs for part in f.parts)]
        
        return [str(f) for f in files]
    
    async def _process_file_batch(self, db: Session, repository: Repository, files: List[str]):
        """Process a batch of files"""
        for file_path in files:
            try:
                await self._process_file(db, repository, file_path)
            except Exception as e:
                logger.error(f"Error processing file {file_path}: {e}")
                continue
    
    async def _process_file(self, db: Session, repository: Repository, file_path: str):
        """Process a single file"""
        try:
            # Read file content
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Parse file to extract symbols
            symbols = self.parser.parse_file(file_path, content)
            
            # Process each symbol
            for symbol_data in symbols:
                await self._process_symbol(db, repository, symbol_data, content)
                
        except Exception as e:
            logger.error(f"Error processing file {file_path}: {e}")
    
    async def _process_symbol(self, db: Session, repository: Repository, symbol_data: Dict[str, Any], file_content: str):
        """Process a single symbol"""
        try:
            # Check if symbol already exists
            existing_symbol = db.query(CodeSymbol).filter(
                CodeSymbol.repository_id == repository.id,
                CodeSymbol.file_path == symbol_data['file_path'],
                CodeSymbol.symbol_name == symbol_data['symbol_name'],
                CodeSymbol.start_line == symbol_data['start_line']
            ).first()
            
            # Calculate content hash
            content_hash = hashlib.md5(symbol_data['content'].encode()).hexdigest()
            
            if existing_symbol:
                # Check if content has changed
                if existing_symbol.embeddings and existing_symbol.embeddings[0].content_hash == content_hash:
                    return  # No changes, skip
                
                # Update existing symbol
                existing_symbol.content = symbol_data['content']
                existing_symbol.end_line = symbol_data['end_line']
                symbol = existing_symbol
            else:
                # Create new symbol
                symbol = CodeSymbol(
                    repository_id=repository.id,
                    file_path=symbol_data['file_path'],
                    symbol_name=symbol_data['symbol_name'],
                    symbol_type=symbol_data['symbol_type'],
                    start_line=symbol_data['start_line'],
                    end_line=symbol_data['end_line'],
                    content=symbol_data['content']
                )
                db.add(symbol)
                db.flush()  # Get the ID
            
            # Generate summary and analysis
            summary = await self.openai_service.generate_summary(
                symbol_data['content'],
                symbol_data['symbol_type'],
                symbol_data['symbol_name']
            )
            
            complexity_metrics = await self.openai_service.analyze_complexity(
                symbol_data['content'],
                symbol_data['symbol_type']
            )
            
            dependencies = await self.openai_service.extract_dependencies(
                symbol_data['content'],
                symbol_data.get('language', 'python')
            )
            
            # Update symbol with analysis
            symbol.summary = summary
            symbol.complexity_metrics = complexity_metrics
            symbol.dependencies = dependencies
            
            # Generate embedding
            embedding_text = f"{symbol_data['symbol_name']} {summary} {symbol_data['content']}"
            embedding = await self.openai_service.get_embedding(embedding_text)
            
            # Store embedding
            if existing_symbol and existing_symbol.embeddings:
                # Update existing embedding
                existing_embedding = existing_symbol.embeddings[0]
                existing_embedding.embedding = embedding
                existing_embedding.content_hash = content_hash
            else:
                # Create new embedding
                new_embedding = Embedding(
                    symbol_id=symbol.id,
                    embedding=embedding,
                    content_hash=content_hash
                )
                db.add(new_embedding)
            
            db.commit()
            
        except Exception as e:
            logger.error(f"Error processing symbol {symbol_data.get('symbol_name', 'unknown')}: {e}")
            db.rollback()
    
    async def delete_repository(self, db: Session, repository_id: int):
        """Delete a repository and all its data"""
        try:
            # Delete embeddings first (due to foreign key constraints)
            db.query(Embedding).filter(
                Embedding.symbol_id.in_(
                    db.query(CodeSymbol.id).filter(CodeSymbol.repository_id == repository_id)
                )
            ).delete(synchronize_session=False)
            
            # Delete call graph relationships
            db.query(CallGraph).filter(
                or_(
                    CallGraph.caller_symbol_id.in_(
                        db.query(CodeSymbol.id).filter(CodeSymbol.repository_id == repository_id)
                    ),
                    CallGraph.callee_symbol_id.in_(
                        db.query(CodeSymbol.id).filter(CodeSymbol.repository_id == repository_id)
                    )
                )
            ).delete(synchronize_session=False)
            
            # Delete symbols
            db.query(CodeSymbol).filter(CodeSymbol.repository_id == repository_id).delete()
            
            # Delete repository
            db.query(Repository).filter(Repository.id == repository_id).delete()
            
            db.commit()
            logger.info(f"Deleted repository {repository_id}")
            
        except Exception as e:
            logger.error(f"Error deleting repository {repository_id}: {e}")
            db.rollback()
            raise
    
    async def get_indexing_status(self, db: Session, repository_id: int) -> Dict[str, Any]:
        """Get indexing status for a repository"""
        try:
            repository = db.query(Repository).filter(Repository.id == repository_id).first()
            if not repository:
                return {"error": "Repository not found"}
            
            symbol_count = db.query(CodeSymbol).filter(CodeSymbol.repository_id == repository_id).count()
            embedding_count = db.query(Embedding).join(CodeSymbol).filter(CodeSymbol.repository_id == repository_id).count()
            
            return {
                "repository_id": repository_id,
                "name": repository.name,
                "last_indexed_at": repository.last_indexed_at,
                "symbol_count": symbol_count,
                "embedding_count": embedding_count,
                "is_indexed": symbol_count > 0
            }
            
        except Exception as e:
            logger.error(f"Error getting indexing status: {e}")
            return {"error": str(e)}
