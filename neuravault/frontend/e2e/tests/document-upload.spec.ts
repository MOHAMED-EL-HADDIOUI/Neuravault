import { test, expect } from '@playwright/test';
import path from 'path';

/**
 * Document Upload E2E Tests
 *
 * Tests document ingestion pipeline:
 * - File upload
 * - Processing status
 * - Document appears in vault
 */

test.describe('Document Upload', () => {
  test.beforeEach(async ({ page }) => {
    // Login before each test
    await page.goto('/login');
    await page.fill('input[name="email"]', process.env.TEST_USER_EMAIL || 'test@example.com');
    await page.fill('input[name="password"]', process.env.TEST_USER_PASSWORD || 'password123');
    await page.click('button[type="submit"]');
    await expect(page).toHaveURL(/\/dashboard/);
  });

  test('should upload a document successfully', async ({ page }) => {
    // Navigate to a vault or create one
    await page.goto('/dashboard');

    // Click on first vault or create new one
    const vaultLink = page.locator('a[href*="/vault/"]').first();
    if (await vaultLink.count() > 0) {
      await vaultLink.click();
    } else {
      // Create new vault
      await page.click('button:has-text("New Vault")');
      await page.fill('input[name="name"]', 'Test Vault');
      await page.click('button[type="submit"]');
    }

    // Find upload button
    const uploadButton = page.locator('button:has-text("Upload"), input[type="file"]').first();

    // Create a test file
    const testFilePath = path.join(__dirname, '../fixtures/test-document.txt');

    // Upload file
    await page.setInputFiles('input[type="file"]', testFilePath);

    // Wait for upload to complete
    await expect(page.locator('text=/uploading|processing/i')).toBeVisible({ timeout: 5000 });

    // Wait for processing to complete
    await expect(page.locator('text=/ready|completed/i')).toBeVisible({ timeout: 30000 });

    // Document should appear in list
    await expect(page.locator('text=test-document.txt')).toBeVisible();
  });

  test('should show error for invalid file type', async ({ page }) => {
    await page.goto('/dashboard');

    const vaultLink = page.locator('a[href*="/vault/"]').first();
    await vaultLink.click();

    // Try to upload invalid file type
    const invalidFile = path.join(__dirname, '../fixtures/invalid.exe');

    await page.setInputFiles('input[type="file"]', invalidFile);

    // Should show error message
    await expect(page.locator('text=/invalid|not supported|file type/i')).toBeVisible();
  });

  test('should handle large file upload', async ({ page }) => {
    await page.goto('/dashboard');

    const vaultLink = page.locator('a[href*="/vault/"]').first();
    await vaultLink.click();

    // Upload large file
    const largeFile = path.join(__dirname, '../fixtures/large-document.pdf');

    await page.setInputFiles('input[type="file"]', largeFile);

    // Should show progress indicator
    await expect(page.locator('[role="progressbar"], text=/uploading/i')).toBeVisible();

    // Wait for completion (longer timeout for large files)
    await expect(page.locator('text=/ready|completed/i')).toBeVisible({ timeout: 60000 });
  });
});
