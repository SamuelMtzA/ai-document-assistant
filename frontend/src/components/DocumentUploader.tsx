/**
 * Document Uploader Component
 *
 * Handles PDF file selection and upload to the backend.
 */

import { useState, useRef } from 'react';
import { uploadDocument } from '../services/api';
import type { DocumentUploadResponse } from '../types';

interface DocumentUploaderProps {
  onDocumentUploaded: (doc: DocumentUploadResponse) => void;
  onError: (error: string) => void;
  onClearError: () => void;
}

export default function DocumentUploader({
  onDocumentUploaded,
  onError,
  onClearError,
}: DocumentUploaderProps) {
  const [isUploading, setIsUploading] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) {
      setSelectedFile(file);
      onClearError();
    }
  };

  const handleUpload = async () => {
    if (!selectedFile) {
      onError('Please select a PDF file first');
      return;
    }

    // Validate file type
    if (selectedFile.type !== 'application/pdf') {
      onError('Please select a valid PDF file');
      return;
    }

    setIsUploading(true);
    onClearError();

    try {
      const response = await uploadDocument(selectedFile);
      onDocumentUploaded(response);
    } catch (err: unknown) {
      const errorMessage =
        err instanceof Error
          ? err.message
          : 'Failed to upload document. Please try again.';
      onError(errorMessage);
    } finally {
      setIsUploading(false);
    }
  };

  const handleDragOver = (event: React.DragEvent) => {
    event.preventDefault();
  };

  const handleDrop = (event: React.DragEvent) => {
    event.preventDefault();
    const file = event.dataTransfer.files?.[0];
    if (file && file.type === 'application/pdf') {
      setSelectedFile(file);
      onClearError();
    } else {
      onError('Please drop a valid PDF file');
    }
  };

  return (
    <div className="document-uploader">
      <h2>Upload Document</h2>

      {/* Drop Zone */}
      <div
        className="drop-zone"
        onDragOver={handleDragOver}
        onDrop={handleDrop}
        onClick={() => fileInputRef.current?.click()}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept="application/pdf"
          onChange={handleFileChange}
          style={{ display: 'none' }}
        />

        {selectedFile ? (
          <div className="selected-file">
            <p>Selected: {selectedFile.name}</p>
            <p className="file-size">
              ({(selectedFile.size / 1024 / 1024).toFixed(2)} MB)
            </p>
          </div>
        ) : (
          <div className="upload-placeholder">
            <p>Drag and drop a PDF file here</p>
            <p>or click to browse</p>
          </div>
        )}
      </div>

      {/* Upload Button */}
      <button
        className="upload-button"
        onClick={handleUpload}
        disabled={!selectedFile || isUploading}
      >
        {isUploading ? 'Uploading...' : 'Upload and Index'}
      </button>

      {isUploading && (
        <div className="loading-indicator">
          <p>Processing document...</p>
          <p className="hint">This may take a moment for large files</p>
        </div>
      )}
    </div>
  );
}
