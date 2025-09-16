import React from 'react';
import { useSearch } from '../context/SearchContext';

const SearchFilters = ({ filters, onFilterChange }) => {
  const { repositories } = useSearch();

  const languages = [...new Set(repositories.map(repo => repo.language))];
  const symbolTypes = ['function', 'class', 'method', 'interface', 'type', 'variable'];

  const handleRepositoryChange = (repositoryId, checked) => {
    const newRepositoryIds = checked
      ? [...filters.repository_ids, repositoryId]
      : filters.repository_ids.filter(id => id !== repositoryId);
    
    onFilterChange({
      ...filters,
      repository_ids: newRepositoryIds
    });
  };

  const handleLanguageChange = (language, checked) => {
    const newLanguages = checked
      ? [...filters.languages, language]
      : filters.languages.filter(lang => lang !== language);
    
    onFilterChange({
      ...filters,
      languages: newLanguages
    });
  };

  const handleSymbolTypeChange = (symbolType, checked) => {
    const newSymbolTypes = checked
      ? [...filters.symbol_types, symbolType]
      : filters.symbol_types.filter(type => type !== symbolType);
    
    onFilterChange({
      ...filters,
      symbol_types: newSymbolTypes
    });
  };

  const handleLimitChange = (limit) => {
    onFilterChange({
      ...filters,
      limit: parseInt(limit)
    });
  };

  const clearFilters = () => {
    onFilterChange({
      repository_ids: [],
      languages: [],
      symbol_types: [],
      file_paths: [],
      limit: 20
    });
  };

  const hasActiveFilters = 
    filters.repository_ids.length > 0 ||
    filters.languages.length > 0 ||
    filters.symbol_types.length > 0 ||
    filters.file_paths.length > 0;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-medium text-gray-900">Search Filters</h3>
        {hasActiveFilters && (
          <button
            onClick={clearFilters}
            className="text-sm text-primary-600 hover:text-primary-700"
          >
            Clear all filters
          </button>
        )}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {/* Repositories */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Repositories
          </label>
          <div className="space-y-2 max-h-32 overflow-y-auto">
            {repositories.map(repository => (
              <label key={repository.id} className="flex items-center">
                <input
                  type="checkbox"
                  checked={filters.repository_ids.includes(repository.id)}
                  onChange={(e) => handleRepositoryChange(repository.id, e.target.checked)}
                  className="h-4 w-4 text-primary-600 focus:ring-primary-500 border-gray-300 rounded"
                />
                <span className="ml-2 text-sm text-gray-700">
                  {repository.name}
                </span>
              </label>
            ))}
          </div>
        </div>

        {/* Languages */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Languages
          </label>
          <div className="space-y-2">
            {languages.map(language => (
              <label key={language} className="flex items-center">
                <input
                  type="checkbox"
                  checked={filters.languages.includes(language)}
                  onChange={(e) => handleLanguageChange(language, e.target.checked)}
                  className="h-4 w-4 text-primary-600 focus:ring-primary-500 border-gray-300 rounded"
                />
                <span className="ml-2 text-sm text-gray-700 capitalize">
                  {language}
                </span>
              </label>
            ))}
          </div>
        </div>

        {/* Symbol Types */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Symbol Types
          </label>
          <div className="space-y-2">
            {symbolTypes.map(symbolType => (
              <label key={symbolType} className="flex items-center">
                <input
                  type="checkbox"
                  checked={filters.symbol_types.includes(symbolType)}
                  onChange={(e) => handleSymbolTypeChange(symbolType, e.target.checked)}
                  className="h-4 w-4 text-primary-600 focus:ring-primary-500 border-gray-300 rounded"
                />
                <span className="ml-2 text-sm text-gray-700 capitalize">
                  {symbolType}
                </span>
              </label>
            ))}
          </div>
        </div>

        {/* Results Limit */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Results Limit
          </label>
          <select
            value={filters.limit}
            onChange={(e) => handleLimitChange(e.target.value)}
            className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:ring-primary-500 focus:border-primary-500 text-sm"
          >
            <option value={10}>10 results</option>
            <option value={20}>20 results</option>
            <option value={50}>50 results</option>
            <option value={100}>100 results</option>
          </select>
        </div>
      </div>
    </div>
  );
};

export default SearchFilters;
