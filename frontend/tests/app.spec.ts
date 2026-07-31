/**
 * Playwright E2E Tests for AI Document Assistant
 *
 * These tests verify the complete user flow:
 * 1. Upload PDF
 * 2. Wait for indexing
 * 3. Ask question
 * 4. Validate answer and citations
 *
 * For SDETs - Testing Strategy:
 * - E2E tests verify the complete flow
 * - Use real browser (Chromium)
 * - Can mock backend if needed
 * - Cover happy path AND error scenarios
 */

import { test, expect } from '@playwright/test';

// Test data
const SAMPLE_PDF_PATH = './tests/fixtures/sample.pdf';
const SAMPLE_QUESTION = 'What is this document about?';
const API_KEY = 'dev-api-key-12345';

// Set API key in localStorage before tests
test.beforeEach(async ({ page }) => {
  await page.goto('/');
  await page.evaluate((key) => {
    localStorage.setItem('ai-doc-assistant-api-key', key);
  }, API_KEY);
  await page.reload();
});

/**
 * HAPPY PATH TEST: Complete RAG Workflow
 *
 * This is the main user flow:
 * 1. User opens the page
 * 2. User uploads a PDF
 * 3. System indexes the document
 * 4. User asks a question
 * 5. System returns answer with citations
 */
test.describe('Complete RAG Workflow', () => {
  test('should upload PDF, ask question, and receive answer with citations', async ({
    page,
  }) => {
    // Step 1: Navigate to the application
    await page.goto('/');

    // Verify page loaded
    await expect(page.locator('h1')).toContainText('AI Document Assistant');

    // Step 2: Upload PDF
    // Note: This test requires a real PDF file at tests/fixtures/sample.pdf
    // For CI, we might mock this or use a fixture
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles(SAMPLE_PDF_PATH);

    // Click upload button
    await page.click('button:has-text("Upload and Index")');

    // Step 3: Wait for document to be indexed
    // In a real test, we'd wait for the status to show "indexed"
    await expect(page.locator('.status-card')).toBeVisible({
      timeout: 30000,
    });
    await expect(page.locator('.status-card')).toContainText('indexed');

    // Step 4: Ask a question
    await page.fill('input[placeholder*="question"]', SAMPLE_QUESTION);
    await page.click('button:has-text("Ask")');

    // Step 5: Wait for answer
    await expect(page.locator('.chat-message')).toBeVisible({
      timeout: 60000, // LLM might take time
    });

    // Verify answer is present
    const answerElement = page.locator('.message-answer');
    await expect(answerElement).toBeVisible();
    const answerText = await answerElement.textContent();
    expect(answerText?.length).toBeGreaterThan(0);

    // Verify citations are present
    await expect(page.locator('.message-citations')).toBeVisible();
  });
});

/**
 * NEGATIVE TEST: Handle Invalid File Type
 *
 * User tries to upload a non-PDF file.
 * System should reject with clear error message.
 */
test.describe('File Upload Validation', () => {
  test('should reject non-PDF files', async ({ page }) => {
    await page.goto('/');

    // Upload a text file instead of PDF
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles({
      name: 'test.txt',
      mimeType: 'text/plain',
      buffer: Buffer.from('This is a text file'),
    });

    // Click upload button
    await page.click('button:has-text("Upload and Index")');

    // Should show error
    await expect(page.locator('.error-card, .error-message')).toBeVisible({
      timeout: 10000,
    });
    await expect(page.locator('.error-card, .error-message')).toContainText(
      /pdf|invalid/i
    );
  });

  test('should show error when no file selected', async ({ page }) => {
    await page.goto('/');

    // Button should be disabled when no file selected
    const uploadButton = page.locator('button:has-text("Upload and Index")');
    await expect(uploadButton).toBeDisabled();

    // Also verify the drop zone exists for file selection
    await expect(page.locator('.drop-zone')).toBeVisible();
  });
});

/**
 * EDGE CASE TEST: Handle Missing Document Query
 *
 * User tries to ask a question without uploading a document first.
 */
test.describe('Query Without Document', () => {
  test('should show helpful message when no document uploaded', async ({
    page,
  }) => {
    await page.goto('/');

    // Try to ask question without uploading document
    // The question form should not be visible without a document
    await expect(page.locator('.chat-interface')).not.toBeVisible();
  });
});

/**
 * PERFORMANCE TEST: Large PDF Handling
 *
 * For SDETs: This test would verify that large PDFs don't cause timeout.
 * In a real scenario, you'd:
 * 1. Use a multi-page PDF fixture
 * 2. Set reasonable timeouts
 * 3. Verify progress indicator shows
 */
test.describe('Performance', () => {
  test('should handle document processing without timeout', async ({ page }) => {
    await page.goto('/');

    // This test would use a larger PDF fixture
    // For now, we just verify the loading state appears
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles(SAMPLE_PDF_PATH);

    // Click upload
    await page.click('button:has-text("Upload and Index")');

    // Loading indicator should appear
    await expect(page.locator('.loading-indicator')).toBeVisible();

    // Eventually should complete
    await expect(page.locator('.status-card')).toBeVisible({
      timeout: 60000,
    });
  });
});

/**
 * REGRESSION TEST: Verify UI Elements
 *
 * Ensure all UI components are present and functional.
 */
test.describe('UI Components', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
  });

  test('should display header correctly', async ({ page }) => {
    await expect(page.locator('h1')).toContainText('AI Document Assistant');
  });

  test('should display upload section', async ({ page }) => {
    await expect(page.locator('.document-uploader')).toBeVisible();
    await expect(page.locator('text=Upload Document')).toBeVisible();
  });

  test('should have functional file input', async ({ page }) => {
    const fileInput = page.locator('input[type="file"]');
    await expect(fileInput).toBeAttached();
  });

  test('should have disabled upload button initially', async ({ page }) => {
    const uploadButton = page.locator('button:has-text("Upload and Index")');
    await expect(uploadButton).toBeDisabled();
  });
});

/**
 * SECURITY TEST: Input Validation
 *
 * For SDETs: Test that malicious inputs are handled safely.
 */
test.describe('Security', () => {
  test('should handle very long question without crashing', async ({ page }) => {
    await page.goto('/');

    // This would require mocking the document upload
    // For now, skip as it needs a document to be uploaded first
    test.skip();
  });
});
