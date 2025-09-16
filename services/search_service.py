from sqlalchemy.orm import Session
from sqlalchemy import text, and_, or_
from pgvector.sqlalchemy import Vector
from typing import List, Dict, Any, Optional
import numpy as np
from rank_bm25 import BM25Okapi
import logging
import time
from models import CodeSymbol, Repository, SearchHistory
from services.openai_service import OpenAIService

logger = logging.getLogger(__name__)

class SearchService:
    def __init__(self, openai_service: OpenAIService):
        self.openai_service = openai_service
        self.vector_weight = 0.7
        self.lexical_weight = 0.3
    
    async def search(self, db: Session, query: str, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """Perform hybrid search combining vector and lexical search"""
        start_time = time.time()
        
        if filters is None:
            filters = {}
        
        # Get query embedding
        query_embedding = await self.openai_service.get_embedding(query)
        
        # Vector search
        vector_results = await self._vector_search(db, query_embedding, filters)
        
        # Lexical search
        lexical_results = await self._lexical_search(db, query, filters)
        
        # Combine results using reciprocal rank fusion
        combined_results = self._combine_results(vector_results, lexical_results)
        
        # Rerank top results
        reranked_results = await self._rerank_results(combined_results, query)
        
        # Apply final filters
        final_results = self._apply_filters(reranked_results, filters)
        
        execution_time = int((time.time() - start_time) * 1000)
        
        # Log search
        self._log_search(db, query, len(final_results), execution_time)
        
        return {
            'results': final_results,
            'total_count': len(final_results),
            'execution_time_ms': execution_time,
            'query': query
        }
    
    async def _vector_search(self, db: Session, query_embedding: List[float], filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Perform vector similarity search"""
        try:
            # Build base query
            query = db.query(CodeSymbol).join(CodeSymbol.embeddings)
            
            # Apply filters
            if 'repository_ids' in filters:
                query = query.filter(CodeSymbol.repository_id.in_(filters['repository_ids']))
            
            if 'languages' in filters:
                query = query.join(Repository).filter(Repository.language.in_(filters['languages']))
            
            if 'symbol_types' in filters:
                query = query.filter(CodeSymbol.symbol_type.in_(filters['symbol_types']))
            
            if 'file_paths' in filters:
                query = query.filter(CodeSymbol.file_path.in_(filters['file_paths']))
            
            # Vector similarity search
            vector_query = text("""
                SELECT cs.*, 
                       (1 - (e.embedding <=> :query_embedding)) as similarity_score
                FROM code_symbols cs
                JOIN embeddings e ON cs.id = e.symbol_id
                WHERE cs.id IN (
                    SELECT cs2.id FROM code_symbols cs2
                    JOIN embeddings e2 ON cs2.id = e2.symbol_id
                    ORDER BY e2.embedding <=> :query_embedding
                    LIMIT 100
                )
                ORDER BY similarity_score DESC
            """)
            
            result = db.execute(vector_query, {"query_embedding": query_embedding})
            
            results = []
            for row in result:
                symbol = db.query(CodeSymbol).filter(CodeSymbol.id == row.id).first()
                if symbol:
                    results.append({
                        'symbol': symbol,
                        'score': float(row.similarity_score),
                        'match_type': 'semantic'
                    })
            
            return results
        except Exception as e:
            logger.error(f"Error in vector search: {e}")
            return []
    
    async def _lexical_search(self, db: Session, query: str, filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Perform lexical search using full-text search"""
        try:
            # Build base query
            query_obj = db.query(CodeSymbol)
            
            # Apply filters
            if 'repository_ids' in filters:
                query_obj = query_obj.filter(CodeSymbol.repository_id.in_(filters['repository_ids']))
            
            if 'languages' in filters:
                query_obj = query_obj.join(Repository).filter(Repository.language.in_(filters['languages']))
            
            if 'symbol_types' in filters:
                query_obj = query_obj.filter(CodeSymbol.symbol_type.in_(filters['symbol_types']))
            
            if 'file_paths' in filters:
                query_obj = query_obj.filter(CodeSymbol.file_path.in_(filters['file_paths']))
            
            # Full-text search
            fts_query = text("""
                SELECT cs.*, 
                       ts_rank(to_tsvector('english', cs.content || ' ' || COALESCE(cs.summary, '')), 
                               plainto_tsquery('english', :query)) as rank_score
                FROM code_symbols cs
                WHERE to_tsvector('english', cs.content || ' ' || COALESCE(cs.summary, '')) 
                      @@ plainto_tsquery('english', :query)
                ORDER BY rank_score DESC
                LIMIT 100
            """)
            
            result = db.execute(fts_query, {"query": query})
            
            results = []
            for row in result:
                symbol = db.query(CodeSymbol).filter(CodeSymbol.id == row.id).first()
                if symbol:
                    results.append({
                        'symbol': symbol,
                        'score': float(row.rank_score),
                        'match_type': 'lexical'
                    })
            
            return results
        except Exception as e:
            logger.error(f"Error in lexical search: {e}")
            return []
    
    def _combine_results(self, vector_results: List[Dict[str, Any]], lexical_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Combine vector and lexical results using reciprocal rank fusion"""
        # Create symbol ID to result mapping
        symbol_results = {}
        
        # Add vector results
        for i, result in enumerate(vector_results):
            symbol_id = result['symbol'].id
            if symbol_id not in symbol_results:
                symbol_results[symbol_id] = {
                    'symbol': result['symbol'],
                    'vector_score': 0,
                    'lexical_score': 0,
                    'vector_rank': float('inf'),
                    'lexical_rank': float('inf')
                }
            
            symbol_results[symbol_id]['vector_score'] = result['score']
            symbol_results[symbol_id]['vector_rank'] = i + 1
        
        # Add lexical results
        for i, result in enumerate(lexical_results):
            symbol_id = result['symbol'].id
            if symbol_id not in symbol_results:
                symbol_results[symbol_id] = {
                    'symbol': result['symbol'],
                    'vector_score': 0,
                    'lexical_score': 0,
                    'vector_rank': float('inf'),
                    'lexical_rank': float('inf')
                }
            
            symbol_results[symbol_id]['lexical_score'] = result['score']
            symbol_results[symbol_id]['lexical_rank'] = i + 1
        
        # Calculate combined scores
        combined_results = []
        for symbol_id, result in symbol_results.items():
            # Reciprocal rank fusion
            rrf_score = 0
            if result['vector_rank'] != float('inf'):
                rrf_score += 1.0 / (60 + result['vector_rank'])
            if result['lexical_rank'] != float('inf'):
                rrf_score += 1.0 / (60 + result['lexical_rank'])
            
            # Weighted combination
            weighted_score = (
                self.vector_weight * result['vector_score'] +
                self.lexical_weight * result['lexical_score']
            )
            
            combined_results.append({
                'symbol': result['symbol'],
                'score': rrf_score + weighted_score,
                'match_type': 'hybrid',
                'vector_score': result['vector_score'],
                'lexical_score': result['lexical_score']
            })
        
        # Sort by combined score
        combined_results.sort(key=lambda x: x['score'], reverse=True)
        
        return combined_results
    
    async def _rerank_results(self, results: List[Dict[str, Any]], query: str) -> List[Dict[str, Any]]:
        """Rerank results using cross-encoder or LLM-based scoring"""
        # For now, just return the top results
        # In a production system, you'd use a cross-encoder model here
        return results[:50]
    
    def _apply_filters(self, results: List[Dict[str, Any]], filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Apply additional filters to results"""
        if 'limit' in filters:
            results = results[:filters['limit']]
        
        return results
    
    def _log_search(self, db: Session, query: str, results_count: int, execution_time: int):
        """Log search query for analytics"""
        try:
            search_log = SearchHistory(
                query=query,
                results_count=results_count,
                execution_time_ms=execution_time
            )
            db.add(search_log)
            db.commit()
        except Exception as e:
            logger.error(f"Error logging search: {e}")
    
    async def get_call_graph(self, db: Session, symbol_id: int, depth: int = 2) -> List[Dict[str, Any]]:
        """Get call graph for a symbol"""
        try:
            # This would implement call graph traversal
            # For now, return empty list
            return []
        except Exception as e:
            logger.error(f"Error getting call graph: {e}")
            return []
