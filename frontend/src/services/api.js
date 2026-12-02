import axios from 'axios';

const API_BASE_URL = '/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const uploadRepositoryZip = async (file) => {
  const formData = new FormData();
  formData.append('file', file);

  const response = await api.post('/repositories/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return response.data;
};

export const importGitHubRepository = async (githubUrl) => {
  const response = await api.post('/repositories/github', { url: githubUrl });
  return response.data;
};

export const fetchRepositories = async () => {
  const response = await api.get('/repositories');
  return response.data;
};

export const fetchRepositoryById = async (id) => {
  const response = await api.get(`/repositories/${id}`);
  return response.data;
};

export const fetchRepositoryDashboard = async (id) => {
  const response = await api.get(`/repositories/${id}/dashboard`);
  return response.data;
};

export const fetchRepositoryFiles = async (id) => {
  const response = await api.get(`/repositories/${id}/files`);
  return response.data;
};

export const fetchFileContent = async (repoId, fileId) => {
  const response = await api.get(`/repositories/${repoId}/files/${fileId}`);
  return response.data;
};

export const deleteRepository = async (id) => {
  const response = await api.delete(`/repositories/${id}`);
  return response.data;
};

// Milestone 3 Semantic Search & Indexing API methods
export const searchRepositoryCode = async (repoId, query, topK = 5) => {
  const response = await api.post(`/repositories/${repoId}/search`, {
    query,
    top_k: topK,
  });
  return response.data;
};

export const triggerRepositoryIndex = async (repoId) => {
  const response = await api.post(`/repositories/${repoId}/index`);
  return response.data;
};

export const fetchRepositoryIndexStatus = async (repoId) => {
  const response = await api.get(`/repositories/${repoId}/index-status`);
  return response.data;
};

export const chatWithRepository = async (repoId, message, conversationId = null) => {
  const response = await api.post(`/repositories/${repoId}/chat`, {
    message,
    conversation_id: conversationId,
  });
  return response.data;
};

export default api;
