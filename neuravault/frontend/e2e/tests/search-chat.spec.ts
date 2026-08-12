import { test, expect } from '@playwright/test';

/**
 * Search and Chat E2E Tests
 * Tests semantic search and AI chat functionality
 */

test.describe('Search and Chat', () => {
  test.beforeEach(async ({ page }) => {
    // Login
    await page.goto('/login');
    await page.fill('input[name="email"]', process.env.TEST_USER_EMAIL || 'test@example.com');
    await page.fill('input[name="password"]', process.env.TEST_USER_PASSWORD || 'TestPassword123!');
    await page.click('button[type="submit"]');
    await expect(page).toHaveURL('/dashboard');

    // Navigate to vault
    await page.click('text=/my vault|first vault/i');
  });

  test('should perform semantic search', async ({ page }) => {
    // Navigate to search
    await page.click('a[href*="search"]');

    // Enter search query
    const searchInput = page.locator('input[placeholder*="Search"]');
    await searchInput.fill('artificial intelligence');
    await searchInput.press('Enter');

    // Should show loading state
    await expect(page.locator('[aria-label="Loading"]')).toBeVisible();

    // Should show search results
    await expect(page.locator('.search-result')).toBeVisible({ timeout: 10000 });

    // Should highlight search terms
    await expect(page.locator('mark')).toBeVisible();

    // Should show relevance scores
    await expect(page.locator('text=/score|relevance/i')).toBeVisible();
  });

  test('should filter search results', async ({ page }) => {
    await page.click('a[href*="search"]');
    await page.fill('input[placeholder*="Search"]', 'test');
    await page.press('input[placeholder*="Search"]', 'Enter');

    // Wait for results
    await expect(page.locator('.search-result')).toBeVisible({ timeout: 10000 });

    // Apply date filter
    await page.click('button:has-text("Filters")');
    await page.click('text=Last 7 days');

    // Results should update
    await expect(page.locator('.search-result')).toBeVisible();
  });

  test('should start AI chat', async ({ page }) => {
    // Navigate to chat
    await page.click('a[href*="chat"]');

    // Should show chat interface
    await expect(page.locator('.chat-interface')).toBeVisible();

    // Should show empty state
    await expect(page.locator('text=/start a conversation|ask questions/i')).toBeVisible();

    // Send a message
    const chatInput = page.locator('textarea[placeholder*="Ask"]');
    await chatInput.fill('What is this vault about?');
    await chatInput.press('Enter');

    // Should show user message
    await expect(page.locator('text=What is this vault about?')).toBeVisible();

    // Should show AI response
    await expect(page.locator('.ai-message')).toBeVisible({ timeout: 30000 });

    // Should show source citations
    await expect(page.locator('text=/source|citation/i')).toBeVisible();
  });

  test('should handle empty search results', async ({ page }) => {
    await page.click('a[href*="search"]');
    await page.fill('input[placeholder*="Search"]', 'xyzabc123nonexistent');
    await page.press('input[placeholder*="Search"]', 'Enter');

    // Should show empty state
    await expect(page.locator('text=/no results|couldn\'t find/i')).toBeVisible({ timeout: 10000 });

    // Should show suggestions
    await expect(page.locator('text=/try different|check spelling/i')).toBeVisible();
  });

  test('should show related documents', async ({ page }) => {
    await page.click('a[href*="search"]');
    await page.fill('input[placeholder*="Search"]', 'test');
    await page.press('input[placeholder*="Search"]', 'Enter');

    // Wait for results
    await expect(page.locator('.search-result')).toBeVisible({ timeout: 10000 });

    // Click on a result
    await page.click('.search-result').first();

    // Should show related documents sidebar
    await expect(page.locator('text=/related|similar/i')).toBeVisible();
    await expect(page.locator('.related-document')).toBeVisible();
  });

  test('should handle chat errors gracefully', async ({ page }) => {
    await page.click('a[href*="chat"]');

    // Simulate network error by blocking API
    await page.route('**/api/v1/chat/**', route => route.abort());

    // Try to send message
    const chatInput = page.locator('textarea[placeholder*="Ask"]');
    await chatInput.fill('Test message');
    await chatInput.press('Enter');

    // Should show error message
    await expect(page.locator('text=/error|failed|try again/i')).toBeVisible();

    // Should show retry button
    await expect(page.locator('button:has-text("Retry")')).toBeVisible();
  });
});
