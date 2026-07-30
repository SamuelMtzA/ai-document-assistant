/**
 * Main App Component
 *
 * This is the root React component that orchestrates the UI.
 * It manages the application state and coordinates between components.
 */

import { useState, useCallback } from 'react';
import DocumentUploader from './components/DocumentUploader';
import ChatInterface from './components/ChatInterface';
import type { DocumentUploadResponse, AnswerResponse } from './types';

function App() {
  // Application state
  const [document, setDocument] = useState<DocumentUploadResponse | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Handle document upload success
  const handleDocumentUploaded = useCallback((doc: DocumentUploadResponse) => {
    setDocument(doc);
    setError(null);
  }, []);

  // Handle upload errors
  const handleUploadError = useCallback((errorMessage: string) => {
    setError(errorMessage);
    setDocument(null);
  }, []);

  // Clear error when starting new upload
  const handleClearError = useCallback(() => {
    setError(null);
  }, []);

  return (
    <div className="app">
      <header className="app-header">
        <h1>AI Document Assistant</h1>
        <p>Upload a PDF and ask questions about its contents</p>
      </header>

      <main className="app-main">
        {/* Document Upload Section */}
        <section className="upload-section">
          <DocumentUploader
            onDocumentUploaded={handleDocumentUploaded}
            onError={handleUploadError}
            onClearError={handleClearError}
          />
        </section>

        {/* Document Status */}
        {document && (
          <section className="status-section">
            <h2>Document Status</h2>
            <div className="status-card">
              <p><strong>Filename:</strong> {document.filename}</p>
              <p><strong>Pages:</strong> {document.page_count}</p>
              <p><strong>Chunks:</strong> {document.chunk_count}</p>
              <p><strong>Status:</strong> {document.status}</p>
            </div>
          </section>
        )}

        {/* Error Display */}
        {error && (
          <section className="error-section">
            <div className="error-card">
              <strong>Error:</strong> {error}
            </div>
          </section>
        )}

        {/* Chat Interface */}
        {document && (
          <section className="chat-section">
            <ChatInterface documentId={document.document_id} />
          </section>
        )}
      </main>

      <footer className="app-footer">
        <p>Built with FastAPI, React, and Azure OpenAI</p>
      </footer>
    </div>
  );
}

export default App;
