/**
 * TypeScript types for the AI Document Assistant
 *
 * These mirror the Pydantic models in the backend.
 * In a production app, you'd generate these from an OpenAPI spec.
 */

export interface DocumentUploadResponse {
  document_id: string;
  filename: string;
  page_count: number;
  chunk_count: number;
  status: 'indexed' | 'processing';
}

export interface RetrievedChunk {
  chunk_id: string;
  text: string;
  page_number: number;
  similarity_score: number;
}

export interface Citation {
  chunk_id: string;
  page_number: number;
  text_preview: string;
}

export interface AnswerResponse {
  answer: string;
  citations: Citation[];
  sources: RetrievedChunk[];
}

export interface QueryRequest {
  question: string;
  top_k?: number;
}

export interface ErrorResponse {
  error: string;
  message: string;
}
