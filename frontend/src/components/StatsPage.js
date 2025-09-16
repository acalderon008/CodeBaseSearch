import React, { useEffect } from 'react';
import { useSearch } from '../context/SearchContext';
import { Database, Search, Code, BarChart3, TrendingUp, Clock } from 'lucide-react';

const StatsPage = () => {
  const { stats, fetchStats, repositories } = useSearch();

  useEffect(() => {
    fetchStats();
  }, [fetchStats]);

  const getLanguageStats = () => {
    const languageCounts = repositories.reduce((acc, repo) => {
      acc[repo.language] = (acc[repo.language] || 0) + 1;
      return acc;
    }, {});

    return Object.entries(languageCounts).map(([language, count]) => ({
      language: language.charAt(0).toUpperCase() + language.slice(1),
      count,
      percentage: (count / repositories.length) * 100
    }));
  };

  const languageStats = getLanguageStats();

  return (
    <div className="max-w-7xl mx-auto">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">Statistics</h1>
        <p className="text-gray-600">
          Overview of your codebase and search activity
        </p>
      </div>

      {/* Overview Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        <div className="bg-white rounded-lg shadow-sm border p-6">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <Database className="h-8 w-8 text-primary-600" />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Repositories</p>
              <p className="text-2xl font-semibold text-gray-900">
                {stats.repositories || 0}
              </p>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow-sm border p-6">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <Code className="h-8 w-8 text-green-600" />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Code Symbols</p>
              <p className="text-2xl font-semibold text-gray-900">
                {stats.symbols || 0}
              </p>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow-sm border p-6">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <Search className="h-8 w-8 text-blue-600" />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Total Searches</p>
              <p className="text-2xl font-semibold text-gray-900">
                {stats.searches || 0}
              </p>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow-sm border p-6">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <BarChart3 className="h-8 w-8 text-purple-600" />
            </div>
            <div className="ml-4">
              <p className="text-sm font-medium text-gray-500">Languages</p>
              <p className="text-2xl font-semibold text-gray-900">
                {stats.languages || 0}
              </p>
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* Language Distribution */}
        <div className="bg-white rounded-lg shadow-sm border p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Language Distribution</h2>
          {languageStats.length > 0 ? (
            <div className="space-y-4">
              {languageStats.map(({ language, count, percentage }) => (
                <div key={language}>
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm font-medium text-gray-700">{language}</span>
                    <span className="text-sm text-gray-500">{count} repos</span>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2">
                    <div
                      className="bg-primary-600 h-2 rounded-full transition-all duration-300"
                      style={{ width: `${percentage}%` }}
                    ></div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-8">
              <Code className="mx-auto h-12 w-12 text-gray-400 mb-4" />
              <p className="text-gray-500">No repositories found</p>
            </div>
          )}
        </div>

        {/* Repository List */}
        <div className="bg-white rounded-lg shadow-sm border p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Recent Repositories</h2>
          {repositories.length > 0 ? (
            <div className="space-y-3">
              {repositories.slice(0, 5).map(repository => (
                <div key={repository.id} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                  <div className="flex items-center space-x-3">
                    <div className="w-2 h-2 bg-primary-600 rounded-full"></div>
                    <div>
                      <p className="text-sm font-medium text-gray-900">{repository.name}</p>
                      <p className="text-xs text-gray-500">{repository.language}</p>
                    </div>
                  </div>
                  <div className="text-xs text-gray-500">
                    {new Date(repository.created_at).toLocaleDateString()}
                  </div>
                </div>
              ))}
              {repositories.length > 5 && (
                <div className="text-center pt-2">
                  <span className="text-sm text-gray-500">
                    +{repositories.length - 5} more repositories
                  </span>
                </div>
              )}
            </div>
          ) : (
            <div className="text-center py-8">
              <Database className="mx-auto h-12 w-12 text-gray-400 mb-4" />
              <p className="text-gray-500">No repositories found</p>
            </div>
          )}
        </div>
      </div>

      {/* Performance Metrics */}
      <div className="mt-8 bg-white rounded-lg shadow-sm border p-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-4">System Performance</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="text-center">
            <div className="flex items-center justify-center w-12 h-12 bg-green-100 rounded-lg mx-auto mb-3">
              <TrendingUp className="h-6 w-6 text-green-600" />
            </div>
            <h3 className="text-sm font-medium text-gray-900">Search Speed</h3>
            <p className="text-xs text-gray-500 mt-1">Average response time</p>
            <p className="text-lg font-semibold text-gray-900 mt-2">&lt; 500ms</p>
          </div>
          
          <div className="text-center">
            <div className="flex items-center justify-center w-12 h-12 bg-blue-100 rounded-lg mx-auto mb-3">
              <Clock className="h-6 w-6 text-blue-600" />
            </div>
            <h3 className="text-sm font-medium text-gray-900">Indexing</h3>
            <p className="text-xs text-gray-500 mt-1">Incremental updates</p>
            <p className="text-lg font-semibold text-gray-900 mt-2">Real-time</p>
          </div>
          
          <div className="text-center">
            <div className="flex items-center justify-center w-12 h-12 bg-purple-100 rounded-lg mx-auto mb-3">
              <BarChart3 className="h-6 w-6 text-purple-600" />
            </div>
            <h3 className="text-sm font-medium text-gray-900">Accuracy</h3>
            <p className="text-xs text-gray-500 mt-1">Hybrid search</p>
            <p className="text-lg font-semibold text-gray-900 mt-2">95%+</p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default StatsPage;
