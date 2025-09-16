import React, { useState, useEffect } from 'react';
import { useSearch } from '../context/SearchContext';
import { Plus, Database, Play, Trash2, RefreshCw, CheckCircle, AlertCircle } from 'lucide-react';

const RepositoryPage = () => {
  const { 
    repositories, 
    createRepository, 
    deleteRepository, 
    indexRepository, 
    getIndexingStatus,
    error,
    setError 
  } = useSearch();
  
  const [showAddForm, setShowAddForm] = useState(false);
  const [newRepository, setNewRepository] = useState({
    name: '',
    path: '',
    language: 'python'
  });
  const [indexingStatus, setIndexingStatus] = useState({});
  const [isSubmitting, setIsSubmitting] = useState(false);

  const languages = [
    { value: 'python', label: 'Python' },
    { value: 'javascript', label: 'JavaScript' },
    { value: 'typescript', label: 'TypeScript' },
    { value: 'java', label: 'Java' },
    { value: 'cpp', label: 'C++' },
    { value: 'go', label: 'Go' },
    { value: 'rust', label: 'Rust' }
  ];

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);
    setError(null);

    try {
      await createRepository(newRepository);
      setNewRepository({ name: '', path: '', language: 'python' });
      setShowAddForm(false);
    } catch (err) {
      // Error is handled by the context
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDelete = async (repositoryId) => {
    if (window.confirm('Are you sure you want to delete this repository? This will remove all indexed data.')) {
      try {
        await deleteRepository(repositoryId);
      } catch (err) {
        // Error is handled by the context
      }
    }
  };

  const handleIndex = async (repositoryId) => {
    try {
      await indexRepository(repositoryId);
      // Refresh status after a short delay
      setTimeout(() => {
        fetchIndexingStatus(repositoryId);
      }, 1000);
    } catch (err) {
      // Error is handled by the context
    }
  };

  const fetchIndexingStatus = async (repositoryId) => {
    const status = await getIndexingStatus(repositoryId);
    if (status) {
      setIndexingStatus(prev => ({
        ...prev,
        [repositoryId]: status
      }));
    }
  };

  useEffect(() => {
    // Fetch indexing status for all repositories
    repositories.forEach(repo => {
      fetchIndexingStatus(repo.id);
    });
  }, [repositories]);

  return (
    <div className="max-w-7xl mx-auto">
      <div className="mb-8">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900 mb-2">Repositories</h1>
            <p className="text-gray-600">
              Manage your code repositories and indexing
            </p>
          </div>
          <button
            onClick={() => setShowAddForm(true)}
            className="flex items-center space-x-2 bg-primary-600 text-white px-4 py-2 rounded-lg hover:bg-primary-700 transition-colors"
          >
            <Plus className="w-5 h-5" />
            <span>Add Repository</span>
          </button>
        </div>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 rounded-md p-4 mb-6">
          <div className="flex">
            <div className="flex-shrink-0">
              <AlertCircle className="h-5 w-5 text-red-400" />
            </div>
            <div className="ml-3">
              <h3 className="text-sm font-medium text-red-800">Error</h3>
              <div className="mt-2 text-sm text-red-700">{error}</div>
            </div>
          </div>
        </div>
      )}

      {/* Add Repository Form */}
      {showAddForm && (
        <div className="bg-white rounded-lg shadow-sm border p-6 mb-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Add New Repository</h2>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Repository Name
                </label>
                <input
                  type="text"
                  value={newRepository.name}
                  onChange={(e) => setNewRepository({...newRepository, name: e.target.value})}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-primary-500 focus:border-primary-500"
                  placeholder="my-project"
                  required
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Language
                </label>
                <select
                  value={newRepository.language}
                  onChange={(e) => setNewRepository({...newRepository, language: e.target.value})}
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-primary-500 focus:border-primary-500"
                >
                  {languages.map(lang => (
                    <option key={lang.value} value={lang.value}>
                      {lang.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Repository Path
              </label>
              <input
                type="text"
                value={newRepository.path}
                onChange={(e) => setNewRepository({...newRepository, path: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-primary-500 focus:border-primary-500"
                placeholder="/path/to/your/repository"
                required
              />
            </div>
            <div className="flex items-center space-x-3">
              <button
                type="submit"
                disabled={isSubmitting}
                className="bg-primary-600 text-white px-4 py-2 rounded-md hover:bg-primary-700 disabled:opacity-50"
              >
                {isSubmitting ? 'Adding...' : 'Add Repository'}
              </button>
              <button
                type="button"
                onClick={() => setShowAddForm(false)}
                className="bg-gray-300 text-gray-700 px-4 py-2 rounded-md hover:bg-gray-400"
              >
                Cancel
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Repositories List */}
      <div className="space-y-4">
        {repositories.length === 0 ? (
          <div className="text-center py-12">
            <Database className="mx-auto h-12 w-12 text-gray-400 mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">No repositories</h3>
            <p className="text-gray-600 mb-4">
              Add your first repository to start searching your codebase
            </p>
            <button
              onClick={() => setShowAddForm(true)}
              className="bg-primary-600 text-white px-4 py-2 rounded-lg hover:bg-primary-700"
            >
              Add Repository
            </button>
          </div>
        ) : (
          repositories.map(repository => {
            const status = indexingStatus[repository.id];
            return (
              <div key={repository.id} className="bg-white rounded-lg shadow-sm border p-6">
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <div className="flex items-center space-x-3 mb-2">
                      <h3 className="text-lg font-semibold text-gray-900">
                        {repository.name}
                      </h3>
                      <span className="px-2 py-1 text-xs font-medium bg-gray-100 text-gray-700 rounded-full">
                        {repository.language}
                      </span>
                      {status?.is_indexed && (
                        <span className="flex items-center space-x-1 text-green-600 text-sm">
                          <CheckCircle className="w-4 h-4" />
                          <span>Indexed</span>
                        </span>
                      )}
                    </div>
                    
                    <div className="text-sm text-gray-600 mb-4">
                      <div className="flex items-center space-x-1">
                        <Database className="w-4 h-4" />
                        <span>{repository.path}</span>
                      </div>
                    </div>

                    {status && (
                      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
                        <div>
                          <span className="text-gray-500">Symbols:</span>
                          <span className="ml-2 font-medium">{status.symbol_count || 0}</span>
                        </div>
                        <div>
                          <span className="text-gray-500">Embeddings:</span>
                          <span className="ml-2 font-medium">{status.embedding_count || 0}</span>
                        </div>
                        <div>
                          <span className="text-gray-500">Last Indexed:</span>
                          <span className="ml-2 font-medium">
                            {status.last_indexed_at 
                              ? new Date(status.last_indexed_at).toLocaleDateString()
                              : 'Never'
                            }
                          </span>
                        </div>
                      </div>
                    )}
                  </div>

                  <div className="flex items-center space-x-2">
                    <button
                      onClick={() => handleIndex(repository.id)}
                      className="flex items-center space-x-1 px-3 py-2 text-sm bg-primary-600 text-white rounded-md hover:bg-primary-700"
                    >
                      <Play className="w-4 h-4" />
                      <span>Index</span>
                    </button>
                    <button
                      onClick={() => fetchIndexingStatus(repository.id)}
                      className="flex items-center space-x-1 px-3 py-2 text-sm bg-gray-100 text-gray-700 rounded-md hover:bg-gray-200"
                    >
                      <RefreshCw className="w-4 h-4" />
                      <span>Refresh</span>
                    </button>
                    <button
                      onClick={() => handleDelete(repository.id)}
                      className="flex items-center space-x-1 px-3 py-2 text-sm bg-red-100 text-red-700 rounded-md hover:bg-red-200"
                    >
                      <Trash2 className="w-4 h-4" />
                      <span>Delete</span>
                    </button>
                  </div>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};

export default RepositoryPage;
