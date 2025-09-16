-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Create repositories table
CREATE TABLE repositories (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    path VARCHAR(500) NOT NULL,
    language VARCHAR(50) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_indexed_at TIMESTAMP,
    UNIQUE(name, path)
);

-- Create code_symbols table for structured code summaries
CREATE TABLE code_symbols (
    id SERIAL PRIMARY KEY,
    repository_id INTEGER REFERENCES repositories(id) ON DELETE CASCADE,
    file_path VARCHAR(500) NOT NULL,
    symbol_name VARCHAR(255) NOT NULL,
    symbol_type VARCHAR(50) NOT NULL, -- function, class, method, variable
    start_line INTEGER NOT NULL,
    end_line INTEGER NOT NULL,
    content TEXT NOT NULL,
    summary TEXT,
    inputs JSONB,
    outputs JSONB,
    side_effects JSONB,
    complexity_metrics JSONB, -- cyclomatic complexity, LOC, etc.
    dependencies JSONB, -- list of called functions/imports
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create embeddings table for vector search
CREATE TABLE embeddings (
    id SERIAL PRIMARY KEY,
    symbol_id INTEGER REFERENCES code_symbols(id) ON DELETE CASCADE,
    embedding vector(1536), -- OpenAI ada-002 embedding dimension
    content_hash VARCHAR(64) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create call_graph table for relationship tracking
CREATE TABLE call_graph (
    id SERIAL PRIMARY KEY,
    caller_symbol_id INTEGER REFERENCES code_symbols(id) ON DELETE CASCADE,
    callee_symbol_id INTEGER REFERENCES code_symbols(id) ON DELETE CASCADE,
    call_type VARCHAR(50), -- direct_call, import, inheritance
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create search_history table
CREATE TABLE search_history (
    id SERIAL PRIMARY KEY,
    query TEXT NOT NULL,
    results_count INTEGER,
    execution_time_ms INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for performance
CREATE INDEX idx_code_symbols_repo ON code_symbols(repository_id);
CREATE INDEX idx_code_symbols_file ON code_symbols(file_path);
CREATE INDEX idx_code_symbols_type ON code_symbols(symbol_type);
CREATE INDEX idx_code_symbols_name ON code_symbols(symbol_name);

-- Create vector index for embeddings
CREATE INDEX idx_embeddings_vector ON embeddings USING hnsw (embedding vector_cosine_ops);

-- Create full-text search index
CREATE INDEX idx_code_symbols_fts ON code_symbols USING gin(to_tsvector('english', content || ' ' || COALESCE(summary, '')));

-- Create call graph indexes
CREATE INDEX idx_call_graph_caller ON call_graph(caller_symbol_id);
CREATE INDEX idx_call_graph_callee ON call_graph(callee_symbol_id);

-- Create search history index
CREATE INDEX idx_search_history_created_at ON search_history(created_at);

-- Create function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create triggers for updated_at
CREATE TRIGGER update_repositories_updated_at BEFORE UPDATE ON repositories
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_code_symbols_updated_at BEFORE UPDATE ON code_symbols
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
