import axios from 'axios';
import { API_CONFIG } from '../config/constants';

// Create axios instances with base configurations
const apiClient = axios.create({
  baseURL: API_CONFIG.BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

const ingestionClient = axios.create({
  baseURL: API_CONFIG.INGESTION_URL,
});

// Query service - handles chat/RAG queries
export const queryService = {
  async query(question, maxContextChunks = API_CONFIG.DEFAULT_MAX_CHUNKS) {
    const response = await apiClient.post('/query', {
      question,
      max_context_chunks: maxContextChunks,
    });
    return response.data;
  },
};

// Documents service - handles document listing
export const documentsService = {
  async list() {
    const response = await apiClient.get('/documents');
    return response.data.documents;
  },
};

// Ingestion service - handles file uploads
export const ingestionService = {
  async uploadFile(file, onUploadProgress) {
    const formData = new FormData();
    formData.append('file', file);

    const response = await ingestionClient.post('/ingest', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
      onUploadProgress,
    });
    return response.data;
  },

  async getProcessingStatus() {
    const response = await ingestionClient.get('/processing-status');
    return response.data;
  },

  async deleteDocument(documentId) {
    const response = await ingestionClient.delete(`/documents/${documentId}`);
    return response.data;
  },
};

// Health check service
export const healthService = {
  async checkOrchestrator() {
    const response = await apiClient.get('/health');
    return response.data;
  },

  async checkIngestion() {
    const response = await ingestionClient.get('/health');
    return response.data;
  },
};
