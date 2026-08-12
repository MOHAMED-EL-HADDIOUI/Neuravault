import { test, expect } from '@playwright/test';

/**
 * Document Management E2E Tests
 * Tests document upload, viewing, search, and deletion
 */

test.describe('Document Management', () => {
  // Login before each test
  test.beforeEach(async ({ page }) => {
    await page.goto('/login');
    await page.fill('input[name="email"]', process.env.TEST_USER_EMAIL || 'test@example.com');
    await page.fill('input[name="password"]', process.env.TEST_USER_PASSWORD || 'TestPassword123!');
    await page.click('button[type="submit"]');
    await expect(page).toHaveURL('/dashboard');
  });

  test('should upload a document', async ({ page }) => {
    // Navigate to vault
    await page.click('text=/my vault|first vault/i');

    // Click upload button
    await page.click('button:has-text("Upload")');

    // Upload file
    const fileInput = page.locator('input[type="file"]');
    await fileInput.setInputFiles({
      name: 'test-document.txt',
      mimeType: 'text/plain',
      buffer: Buffer.from('This is a test document for E2E testing.')
    });

    // Should show upload progress
    await expect(page.locator('text=/uploading|processing/i')).toBeVisible();

    // Wait for upload to complete
    await expect(page.locator('text=/upload.*complete|ready/i')).toBeVisible({ timeout: 30000 });

    // Document should appear in list
    await expect(page.locator('text=test-document.txt')).toBeVisible();
  });

  test('should view document details', async ({ page }) => {
    // Navigate to vault
    await page.click('text=/my vault|first vault/i');

    // Click on a document
    await page.click('.document-card').first();

    // Should navigate to document page
    await expect(page).toHaveURL(/\/vault\/.*\/document\/.*/);

    // Should show document content
    await expect(page.locator('.document-viewer')).toBeVisible();

    // Should show document metadata
    await expect(page.locator('text=/uploaded|created/i')).toBeVisible();
  });

  test('should search documents', async ({ page }) => {
    // Navigate to vault
    await page.click('text=/my vault|first vault/i');

    // Click search
    await page.click('a[href*="search"]');

    // Enter search query
    await page.fill('input[placeholder*="Search"]', 'test');
    await page.press('input[placeholder*="Search"]', 'Enter');

    // Should show search results
    await expect(page.locator('.search-result')).toBeVisible({ timeout: 10000 });

    // Results should contain search term
    await expect(page.locator('text=/test/i')).toBeVisible();
  });

  test('should delete a document', async ({ page }) => {
    // Navigate to vault
    await page.click('text=/my vault|first vault/i');

    // Click document menu
    await page.click('.document-card button[aria-label="More options"]').first();

    // Click delete
    await page.click('text=Delete');

    // Should show confirmation dialog
    await expect(page.locator('text=/are you sure|confirm/i')).toBeVisible();

    // Confirm deletion
    await page.click('button:has-text("Delete")');

    // Should show success message
    await expect(page.locator('text=/deleted|removed/i')).toBeVisible();
  });

  test('should handle empty vault state', async ({ page }) => {
    // Create new vault
    await page.click('button:has-text("New Vault")');
    await page.fill('input[name="name"]', `Test Vault ${Date.now()}`);
    await page.click('button[type="submit"]');

    // Should show empty state
    await expect(page.locator('text=/no documents|upload your first/i')).toBeVisible();

    // Should show upload CTA
    await expect(page.locator('button:has-text("Upload")')).toBeVisible();
  });

  test('should filter documents by type', async ({ page }) => {
    // Navigate to vault
    await page.click('text=/my vault|first vault/i');

    // Click filter dropdown
    await page.click('button:has-text("Filter")');

    // Select PDF filter
    await page.click('text=PDF');

    // Should show only PDF documents
    const documents = page.locator('.document-card');
    await expect(documents.first()).toContainText('.pdf');
  });
});
