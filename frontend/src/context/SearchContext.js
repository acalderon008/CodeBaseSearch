import React, { createContext, useContext, useState, useCallback, useEffect } from 'react';
import axios from 'axios';

const SearchContext = createContext();

export const useSearch = () => {
  const context = useContext(SearchContext);
  if (!context) {
    throw new Error('useSearch must be used within a SearchProvider');
  }
  return context;
};

export const SearchProvider = ({ children }) => {
  const [repositories, setRepositories] = useState([]);
  const [searchResults, setSearchResults] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [stats, setStats] = useState({});

  const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

  const api = axios.create({
    baseURL: API_BASE_URL,
    timeout: 30000,
  });

  // Repository management
  const fetchRepositories = useCallback(async () => {
    try {
      const response = await api.get('/repositories');
      setRepositories(response.data);
    } catch (err) {
      setError('Failed to fetch repositories');
      console.error('Error fetching repositories:', err);
    }
  }, [api]);

  const createRepository = useCallback(async (repositoryData) => {
    try {
      const response = await api.post('/repositories', repositoryData);
      setRepositories(prev => [...prev, response.data]);
      return response.data;
    } catch (err) {
      setError('Failed to create repository');
      console.error('Error creating repository:', err);
      throw err;
    }
  }, [api]);

  const deleteRepository = useCallback(async (repositoryId) => {
    try {
      await api.delete(`/repositories/${repositoryId}`);
      setRepositories(prev => prev.filter(repo => repo.id !== repositoryId));
    } catch (err) {
      setError('Failed to delete repository');
      console.error('Error deleting repository:', err);
      throw err;
    }
  }, [api]);

  const indexRepository = useCallback(async (repositoryId, force = false) => {
    try {
      await api.post(`/repositories/${repositoryId}/index`, null, {
        params: { force }
      });
    } catch (err) {
      setError('Failed to start indexing');
      console.error('Error starting indexing:', err);
      throw err;
    }
  }, [api]);

  const getIndexingStatus = useCallback(async (repositoryId) => {
    try {
      const response = await api.get(`/repositories/${repositoryId}/status`);
      return response.data;
    } catch (err) {
      console.error('Error getting indexing status:', err);
      return null;
    }
  }, [api]);

  // Search functionality
  const searchCode = useCallback(async (query, filters = {}) => {
    setIsLoading(true);
    setError(null);
    
    try {
      const response = await api.post('/search', {
        query,
        ...filters
      });
      setSearchResults(response.data.results);
      return response.data;
    } catch (err) {
      setError('Search failed');
      console.error('Error searching code:', err);
      throw err;
    } finally {
      setIsLoading(false);
    }
  }, [api]);

  const getSearchSuggestions = useCallback(async (query) => {
    try {
      const response = await api.get('/search/suggestions', {
        params: { q: query, limit: 10 }
      });
      return response.data;
    } catch (err) {
      console.error('Error getting suggestions:', err);
      return [];
    }
  }, [api]);

  // Statistics
  const fetchStats = useCallback(async () => {
    try {
      const response = await api.get('/stats');
      setStats(response.data);
    } catch (err) {
      console.error('Error fetching stats:', err);
    }
  }, [api]);

  // Load initial data
  useEffect(() => {
    fetchRepositories();
    fetchStats();
  }, [fetchRepositories, fetchStats]);

  const value = {
    repositories,
    searchResults,
    isLoading,
    error,
    stats,
    fetchRepositories,
    createRepository,
    deleteRepository,
    indexRepository,
    getIndexingStatus,
    searchCode,
    getSearchSuggestions,
    fetchStats,
    setError,
  };

  return (
    <SearchContext.Provider value={value}>
      {children}
    </SearchContext.Provider>
  );
};
