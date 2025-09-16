import React, { useState, useEffect } from 'react';
import { useSearch } from '../context/SearchContext';
import SearchBar from './SearchBar';
import SearchResults from './SearchResults';
import SearchFilters from './SearchFilters';
import { Search, Filter } from 'lucide-react';

const SearchPage = () => {
  const { searchResults, isLoading, error } = useSearch();
  const [query, setQuery] = useState('');
  const [filters, setFilters] = useState({
    repository_ids: [],
    languages: [],
    symbol_types: [],
    file_paths: [],
    limit: 20
  });
  const [showFilters, setShowFilters] = useState(false);

  const handleSearch = async (searchQuery, searchFilters = filters) => {
    setQuery(searchQuery);
    setFilters(searchFilters);
  };

  const handleFilterChange = (newFilters) => {
    setFilters(newFilters);
    if (query) {
      handleSearch(query, newFilters);
    }
  };

  return (
    <div className="max-w-7xl mx-auto">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">Code Search</h1>
        <p className="text-gray-600">
          Search through your codebase using natural language queries
        </p>
      </div>

      <div className="bg-white rounded-lg shadow-sm border p-6 mb-6">
        <div className="flex items-center space-x-4">
          <div className="flex-1">
            <SearchBar onSearch={handleSearch} />
          </div>
          <button
            onClick={() => setShowFilters(!showFilters)}
            className={`flex items-center space-x-2 px-4 py-2 rounded-md border transition-colors ${
              showFilters
                ? 'bg-primary-100 border-primary-300 text-primary-700'
                : 'bg-white border-gray-300 text-gray-700 hover:bg-gray-50'
            }`}
          >
            <Filter className="w-4 h-4" />
            <span>Filters</span>
          </button>
        </div>

        {showFilters && (
          <div className="mt-4 pt-4 border-t">
            <SearchFilters
              filters={filters}
              onFilterChange={handleFilterChange}
            />
          </div>
        )}
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 rounded-md p-4 mb-6">
          <div className="flex">
            <div className="flex-shrink-0">
              <Search className="h-5 w-5 text-red-400" />
            </div>
            <div className="ml-3">
              <h3 className="text-sm font-medium text-red-800">Search Error</h3>
              <div className="mt-2 text-sm text-red-700">{error}</div>
            </div>
          </div>
        </div>
      )}

      <SearchResults
        results={searchResults}
        isLoading={isLoading}
        query={query}
      />
    </div>
  );
};

export default SearchPage;
