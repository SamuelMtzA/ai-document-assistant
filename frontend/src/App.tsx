/**
 * Main App Component
 *
 * This is the root React component that orchestrates the UI.
 * It manages the application state and coordinates between components.
 */

import { useState, useCallback, useEffect } from 'react';
import DocumentUploader from './components/DocumentUploader';
import ChatInterface from './components/ChatInterface';
import ApiKeyInput, { getApiKey } from './components/ApiKeyInput';
import type { DocumentUploadResponse } from './types';

function App() {
  // Application state
  const [document, setDocument] = useState<DocumentUploadResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [apiKey, setApiKey] = useState<string | null>(null);
  const [isReady, setIsReady] = useState(false);

  // Check for stored API key on mount
  useEffect(() => {
    const storedKey = getApiKey();
    if (storedKey) {
      setApiKey(storedKey);
    }
    setIsReady(true);
  }, []);

  // Handle API key set
  const handleApiKeySet = useCallback((key: string) => {
    setApiKey(key || null);
  }, []);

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

  // Show loading while checking for API key
  if (!isReady) {
    return (
      <div className="app">
        <div className="loading-screen">Loading...</div>
      </div>
    );
  }

  // Require API key before showing main content
  if (!apiKey) {
    return (
      <div className="app">
        <header className="app-header">
          <h1>AI Document Assistant</h1>
          <p>Upload a PDF and ask questions about its contents</p>
        </header>
        <main className="app-main">
          <section className="auth-section">
            <h2>Authentication Required</h2>
            <p className="auth-description">
              Please enter your API key to access the application.
            </p>
            <ApiKeyInput onApiKeySet={handleApiKeySet} />
          </section>
        </main>
        <footer className="app-footer">
          <p>Built with FastAPI, React, and Azure OpenAI</p>
        </footer>
      </div>
    );
  }

  return (
    <div className="app">
      <header className="app-header">
        <div className="header-content">
          <div>
            <h1>AI Document Assistant</h1>
            <p>Upload a PDF and ask questions about its contents</p>
          </div>
          <ApiKeyInput onApiKeySet={handleApiKeySet} />
        </div>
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
