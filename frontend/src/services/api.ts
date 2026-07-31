/**
 * API Service for Backend Communication
 *
 * This service handles all HTTP communication with the FastAPI backend.
 * Think of it as the "HTTP client" layer - similar to RestTemplate in Java
 * or Axios in other JavaScript apps.
 */

import axios from 'axios';
import type {
  DocumentUploadResponse,
  AnswerResponse,
  QueryRequest,
} from '../types';

const API_BASE_URL = '/api';
const API_KEY_STORAGE = 'ai-doc-assistant-api-key';

const getApiKey = (): string | null => {
  return localStorage.getItem(API_KEY_STORAGE);
};

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use((config) => {
  const apiKey = getApiKey();
  if (apiKey) {
    config.headers['X-API-Key'] = apiKey;
  }
  return config;
});

/**
 * Upload a PDF document for indexing
 *
 * IMPORTANT CONCEPT: Multipart Form Data
 * ========================================
 * File uploads can't use JSON - they use "multipart/form-data".
 * This is like sending a letter with an attachment:
 * - Part 1: Metadata (filename, content-type)
 * - Part 2: The actual file bytes
 *
 * In Java: you'd use @RequestPart with MultipartFile
 * In axios: use FormData and set Content-Type to multipart/form-data
 */
export const uploadDocument = async (file: File): Promise<DocumentUploadResponse> => {
  const formData = new FormData();
  formData.append('file', file);

  const response = await apiClient.post<DocumentUploadResponse>(
    '/documents/upload',
    formData,
    {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    }
  );

  return response.data;
};

/**
 * Query the document with a question
 *
 * This triggers the full RAG pipeline:
 * 1. Embed the question
 * 2. Search for similar chunks
 * 3. Build prompt with context
 * 4. Generate answer
 * 5. Return with citations
 */
export const queryDocument = async (request: QueryRequest): Promise<AnswerResponse> => {
  const response = await apiClient.post<AnswerResponse>(
    '/documents/query',
    request
  );

  return response.data;
};

/**
 * Health check - verify API is running
 */
export const healthCheck = async (): Promise<{ status: string }> => {
  const response = await apiClient.get('/health');
  return response.data;
};
