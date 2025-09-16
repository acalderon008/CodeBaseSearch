from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from typing import List, Optional
import logging

from config import settings
from database import get_db, get_redis
from models import (
    RepositoryCreate, RepositoryResponse, 
    SearchRequest, SearchResponse, 
    CodeSymbolResponse
)
from services.openai_service import OpenAIService
from services.search_service import SearchService
from services.indexing_service import IndexingService

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    debug=settings.debug
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this properly for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
openai_service = OpenAIService()
search_service = SearchService(openai_service)
indexing_service = IndexingService(openai_service)

@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Code Search API",
        "version": settings.api_version,
        "docs": "/docs",
        "health": "/health"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "version": settings.api_version}

# Repository endpoints
@app.post("/repositories", response_model=RepositoryResponse)
async def create_repository(
    repository: RepositoryCreate,
    db: Session = Depends(get_db)
):
    """Create a new repository"""
    try:
        # Check if repository already exists
        existing = db.query(Repository).filter(
            Repository.name == repository.name,
            Repository.path == repository.path
        ).first()
        
        if existing:
            raise HTTPException(status_code=400, detail="Repository already exists")
        
        # Create repository
        db_repository = Repository(
            name=repository.name,
            path=repository.path,
            language=repository.language
        )
        db.add(db_repository)
        db.commit()
        db.refresh(db_repository)
        
        return db_repository
        
    except Exception as e:
        logger.error(f"Error creating repository: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/repositories", response_model=List[RepositoryResponse])
async def list_repositories(db: Session = Depends(get_db)):
    """List all repositories"""
    try:
        repositories = db.query(Repository).all()
        return repositories
    except Exception as e:
        logger.error(f"Error listing repositories: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/repositories/{repository_id}", response_model=RepositoryResponse)
async def get_repository(repository_id: int, db: Session = Depends(get_db)):
    """Get a specific repository"""
    try:
        repository = db.query(Repository).filter(Repository.id == repository_id).first()
        if not repository:
            raise HTTPException(status_code=404, detail="Repository not found")
        return repository
    except Exception as e:
        logger.error(f"Error getting repository: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/repositories/{repository_id}")
async def delete_repository(
    repository_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Delete a repository and all its data"""
    try:
        repository = db.query(Repository).filter(Repository.id == repository_id).first()
        if not repository:
            raise HTTPException(status_code=404, detail="Repository not found")
        
        # Delete in background
        background_tasks.add_task(indexing_service.delete_repository, db, repository_id)
        
        return {"message": "Repository deletion started"}
    except Exception as e:
        logger.error(f"Error deleting repository: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Indexing endpoints
@app.post("/repositories/{repository_id}/index")
async def index_repository(
    repository_id: int,
    background_tasks: BackgroundTasks,
    force: bool = Query(False, description="Force reindexing even if already indexed"),
    db: Session = Depends(get_db)
):
    """Start indexing a repository"""
    try:
        repository = db.query(Repository).filter(Repository.id == repository_id).first()
        if not repository:
            raise HTTPException(status_code=404, detail="Repository not found")
        
        # Start indexing in background
        background_tasks.add_task(indexing_service.index_repository, db, repository_id, force)
        
        return {"message": "Indexing started", "repository_id": repository_id}
    except Exception as e:
        logger.error(f"Error starting indexing: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/repositories/{repository_id}/status")
async def get_indexing_status(repository_id: int, db: Session = Depends(get_db)):
    """Get indexing status for a repository"""
    try:
        status = await indexing_service.get_indexing_status(db, repository_id)
        return status
    except Exception as e:
        logger.error(f"Error getting indexing status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Search endpoints
@app.post("/search", response_model=SearchResponse)
async def search_code(
    search_request: SearchRequest,
    db: Session = Depends(get_db)
):
    """Search code using natural language queries"""
    try:
        # Convert request to filters
        filters = {
            "repository_ids": search_request.repository_ids,
            "languages": search_request.languages,
            "symbol_types": search_request.symbol_types,
            "file_paths": search_request.file_paths,
            "limit": search_request.limit
        }
        
        # Perform search
        search_results = await search_service.search(db, search_request.query, filters)
        
        # Convert to response format
        results = []
        for result in search_results['results']:
            symbol_response = CodeSymbolResponse.from_orm(result['symbol'])
            results.append({
                "symbol": symbol_response,
                "score": result['score'],
                "match_type": result['match_type'],
                "highlighted_content": None,  # TODO: Implement highlighting
                "call_chain": None  # TODO: Implement call chain
            })
        
        return SearchResponse(
            results=results,
            total_count=search_results['total_count'],
            execution_time_ms=search_results['execution_time_ms'],
            query=search_request.query
        )
        
    except Exception as e:
        logger.error(f"Error searching code: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/search/suggestions")
async def get_search_suggestions(
    q: str = Query(..., description="Search query"),
    limit: int = Query(10, description="Number of suggestions"),
    db: Session = Depends(get_db)
):
    """Get search suggestions based on query"""
    try:
        # Simple implementation - return recent queries
        suggestions = db.query(SearchHistory.query).filter(
            SearchHistory.query.ilike(f"%{q}%")
        ).distinct().limit(limit).all()
        
        return [s.query for s in suggestions]
    except Exception as e:
        logger.error(f"Error getting suggestions: {e}")
        return []

# Statistics endpoints
@app.get("/stats")
async def get_stats(db: Session = Depends(get_db)):
    """Get system statistics"""
    try:
        from models import Repository, CodeSymbol, SearchHistory
        
        stats = {
            "repositories": db.query(Repository).count(),
            "symbols": db.query(CodeSymbol).count(),
            "searches": db.query(SearchHistory).count(),
            "languages": db.query(Repository.language).distinct().count()
        }
        
        return stats
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
