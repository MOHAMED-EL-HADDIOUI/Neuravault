import { test, expect } from '@playwright/test';

/**
 * Semantic Search E2E Tests
 *
 * Tests search functionality:
 * - Search query execution
 * - Results display
 * - Search highlighting
 * - Keyboard shortcuts
 */

test.describe('Semantic Search', () => {
  test.beforeEach(async ({ page }) => {
    // Login and navigate to vault
    await page.goto('/login');
    await page.fill('input[name="email"]', process.env.TEST_USER_EMAIL || 'test@example.com');
    await page.fill('input[name="password"]', process.env.TEST_USER_PASSWORD || 'password123');
    await page.click('button[type="submit"]');

    // Navigate to first vault
    await page.click('a[href*="/vault/"]');
  });

  test('should perform semantic search', async ({ page }) => {
    // Find search input
    const searchInput = page.locator('input[type="text"][placeholder*="search" i]');
    await expect(searchInput).toBeVisible();

    // Enter search query
    await searchInput.fill('artificial intelligence');

    // Submit search
    await page.keyboard.press('Enter');

    // Wait for results
    await expect(page.locator('[data-testid="search-results"], .search-results')).toBeVisible({ timeout: 10000 });

    // Should show at least one result
    const results = page.locator('[data-testid="search-result"], .search-result');
    await expect(results.first()).toBeVisible();

    // Results should contain similarity scores
    await expect(page.locator('text=/similarity|relevance|score/i')).toBeVisible();
  });

  test('should use keyboard shortcut to focus search', async ({ page }) => {
    // Press Ctrl+K (or Cmd+K on Mac)
    await page.keyboard.press('Control+K');

    // Search input should be focused
    const searchInput = page.locator('input[type="text"][placeholder*="search" i]');
    await expect(searchInput).toBeFocused();
  });

  test('should show empty state for no results', async ({ page }) => {
    const searchInput = page.locator('input[type="text"][placeholder*="search" i]');

    // Search for something that won't match
    await searchInput.fill('xyzabc123nonexistent');
    await page.keyboard.press('Enter');

    // Should show no results message
    await expect(page.locator('text=/no results|nothing found|try different/i')).toBeVisible();
  });

  test('should clear search results', async ({ page }) => {
    const searchInput = page.locator('input[type="text"][placeholder*="search" i]');

    // Perform search
    await searchInput.fill('test query');
    await page.keyboard.press('Enter');

    // Wait for results
    await expect(page.locator('[data-testid="search-results"]')).toBeVisible();

    // Click clear button
    await page.click('button[aria-label*="clear" i]');

    // Search input should be empty
    await expect(searchInput).toHaveValue('');

    // Results should be cleared
    await expect(page.locator('[data-testid="search-results"]')).not.toBeVisible();
  });

  test('should highlight search terms in results', async ({ page }) => {
    const searchInput = page.locator('input[type="text"][placeholder*="search" i]');

    await searchInput.fill('machine learning');
    await page.keyboard.press('Enter');

    // Wait for results
    await expect(page.locator('[data-testid="search-result"]').first()).toBeVisible();

    // Check for highlighted terms (mark or strong tags)
    const highlighted = page.locator('mark, strong, .highlight');
    await expect(highlighted.first()).toBeVisible();
  });
});
