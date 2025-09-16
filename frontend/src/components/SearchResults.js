import React from 'react';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { tomorrow } from 'react-syntax-highlighter/dist/esm/styles/prism';
import { FileText, Clock, Star, Code, ExternalLink } from 'lucide-react';

const SearchResults = ({ results, isLoading, query }) => {
  const getLanguageFromPath = (filePath) => {
    const extension = filePath.split('.').pop().toLowerCase();
    const languageMap = {
      'py': 'python',
      'js': 'javascript',
      'jsx': 'jsx',
      'ts': 'typescript',
      'tsx': 'tsx',
      'java': 'java',
      'cpp': 'cpp',
      'cc': 'cpp',
      'cxx': 'cpp',
      'hpp': 'cpp',
      'h': 'cpp',
      'go': 'go',
      'rs': 'rust'
    };
    return languageMap[extension] || 'text';
  };

  const getMatchTypeColor = (matchType) => {
    const colors = {
      semantic: 'bg-blue-100 text-blue-800',
      lexical: 'bg-green-100 text-green-800',
      hybrid: 'bg-purple-100 text-purple-800'
    };
    return colors[matchType] || 'bg-gray-100 text-gray-800';
  };

  const formatScore = (score) => {
    return (score * 100).toFixed(1);
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <div className="flex items-center space-x-3">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
          <span className="text-gray-600">Searching...</span>
        </div>
      </div>
    );
  }

  if (!query) {
    return (
      <div className="text-center py-12">
        <Code className="mx-auto h-12 w-12 text-gray-400 mb-4" />
        <h3 className="text-lg font-medium text-gray-900 mb-2">Start searching your codebase</h3>
        <p className="text-gray-600">
          Enter a natural language query to find relevant code snippets
        </p>
      </div>
    );
  }

  if (results.length === 0) {
    return (
      <div className="text-center py-12">
        <FileText className="mx-auto h-12 w-12 text-gray-400 mb-4" />
        <h3 className="text-lg font-medium text-gray-900 mb-2">No results found</h3>
        <p className="text-gray-600">
          Try adjusting your search query or filters
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-semibold text-gray-900">
          Search Results ({results.length})
        </h2>
        <div className="text-sm text-gray-500">
          Query: "{query}"
        </div>
      </div>

      <div className="space-y-4">
        {results.map((result, index) => (
          <div
            key={`${result.symbol.id}-${index}`}
            className="bg-white rounded-lg shadow-sm border hover:shadow-md transition-shadow"
          >
            <div className="p-6">
              {/* Header */}
              <div className="flex items-start justify-between mb-4">
                <div className="flex-1">
                  <div className="flex items-center space-x-3 mb-2">
                    <h3 className="text-lg font-semibold text-gray-900">
                      {result.symbol.symbol_name}
                    </h3>
                    <span className={`px-2 py-1 text-xs font-medium rounded-full ${getMatchTypeColor(result.match_type)}`}>
                      {result.match_type}
                    </span>
                    <span className="text-sm text-gray-500">
                      {formatScore(result.score)}% match
                    </span>
                  </div>
                  
                  <div className="flex items-center space-x-4 text-sm text-gray-600">
                    <div className="flex items-center space-x-1">
                      <FileText className="w-4 h-4" />
                      <span>{result.symbol.file_path}</span>
                    </div>
                    <div className="flex items-center space-x-1">
                      <Code className="w-4 h-4" />
                      <span className="capitalize">{result.symbol.symbol_type}</span>
                    </div>
                    <div className="flex items-center space-x-1">
                      <span>Lines {result.symbol.start_line}-{result.symbol.end_line}</span>
                    </div>
                  </div>
                </div>
                
                <button className="flex items-center space-x-1 text-sm text-primary-600 hover:text-primary-700">
                  <ExternalLink className="w-4 h-4" />
                  <span>Open</span>
                </button>
              </div>

              {/* Summary */}
              {result.symbol.summary && (
                <div className="mb-4 p-3 bg-gray-50 rounded-md">
                  <p className="text-sm text-gray-700">{result.symbol.summary}</p>
                </div>
              )}

              {/* Code Preview */}
              <div className="border rounded-md overflow-hidden">
                <div className="bg-gray-50 px-4 py-2 border-b flex items-center justify-between">
                  <span className="text-sm font-medium text-gray-700">
                    {result.symbol.file_path}
                  </span>
                  <span className="text-xs text-gray-500">
                    Lines {result.symbol.start_line}-{result.symbol.end_line}
                  </span>
                </div>
                <SyntaxHighlighter
                  language={getLanguageFromPath(result.symbol.file_path)}
                  style={tomorrow}
                  showLineNumbers
                  startingLineNumber={result.symbol.start_line}
                  customStyle={{
                    margin: 0,
                    fontSize: '14px',
                    lineHeight: '1.5'
                  }}
                  wrapLines
                  lineProps={(lineNumber) => {
                    const style = { display: 'block' };
                    if (lineNumber >= result.symbol.start_line && lineNumber <= result.symbol.end_line) {
                      style.backgroundColor = 'rgba(59, 130, 246, 0.1)';
                    }
                    return { style };
                  }}
                >
                  {result.symbol.content}
                </SyntaxHighlighter>
              </div>

              {/* Metadata */}
              {(result.symbol.complexity_metrics || result.symbol.dependencies) && (
                <div className="mt-4 pt-4 border-t">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {result.symbol.complexity_metrics && (
                      <div>
                        <h4 className="text-sm font-medium text-gray-700 mb-2">Complexity</h4>
                        <div className="space-y-1 text-sm text-gray-600">
                          {result.symbol.complexity_metrics.cyclomatic_complexity && (
                            <div>Cyclomatic: {result.symbol.complexity_metrics.cyclomatic_complexity}</div>
                          )}
                          {result.symbol.complexity_metrics.lines_of_code && (
                            <div>Lines: {result.symbol.complexity_metrics.lines_of_code}</div>
                          )}
                        </div>
                      </div>
                    )}
                    
                    {result.symbol.dependencies && result.symbol.dependencies.length > 0 && (
                      <div>
                        <h4 className="text-sm font-medium text-gray-700 mb-2">Dependencies</h4>
                        <div className="flex flex-wrap gap-1">
                          {result.symbol.dependencies.slice(0, 5).map((dep, idx) => (
                            <span
                              key={idx}
                              className="px-2 py-1 bg-gray-100 text-gray-700 text-xs rounded"
                            >
                              {dep}
                            </span>
                          ))}
                          {result.symbol.dependencies.length > 5 && (
                            <span className="px-2 py-1 bg-gray-100 text-gray-500 text-xs rounded">
                              +{result.symbol.dependencies.length - 5} more
                            </span>
                          )}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default SearchResults;
