/**
 * Neuravault Chrome Extension - Content Script
 * Runs on all web pages to capture selections and page content
 */

// Track selected text
let lastSelectedText = '';

// Listen for text selection
document.addEventListener('selectionchange', () => {
  const selection = window.getSelection();
  const text = selection.toString().trim();

  if (text !== lastSelectedText) {
    lastSelectedText = text;

    // Send to background script
    chrome.runtime.sendMessage({
      type: 'selection',
      text: text,
      url: window.location.href,
      title: document.title,
    });
  }
});

// Listen for messages from popup or background
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.type === 'getSelection') {
    const selection = window.getSelection().toString().trim();
    sendResponse({ text: selection });
    return true;
  }

  if (message.type === 'getPageContent') {
    const content = extractPageContent();
    sendResponse(content);
    return true;
  }

  if (message.type === 'ping') {
    sendResponse({ status: 'ok' });
    return true;
  }
});

// Extract comprehensive page content
function extractPageContent() {
  const article = findArticleContent();

  return {
    title: document.title,
    url: window.location.href,
    content: article?.text || document.body.innerText,
    html: article?.html || document.body.innerHTML,
    excerpt: article?.excerpt || generateExcerpt(),
    author: findAuthor(),
    publishedDate: findPublishedDate(),
    siteName: findSiteName(),
    tags: extractTags(),
    readingTime: estimateReadingTime(article?.text || document.body.innerText),
  };
}

// Find main article content using readability-like heuristics
function findArticleContent() {
  // Common article container selectors
  const selectors = [
    'article',
    '[role="main"]',
    '.article-content',
    '.post-content',
    '.entry-content',
    '.content-area',
    'main',
    '#content',
    '.content',
  ];

  for (const selector of selectors) {
    const element = document.querySelector(selector);
    if (element) {
      const text = element.innerText.trim();
      if (text.length > 500) {
        return {
          element,
          text,
          html: element.innerHTML,
          excerpt: text.substring(0, 300) + '...',
        };
      }
    }
  }

  // Fallback: find element with most text content
  const paragraphs = document.querySelectorAll('p');
  let bestElement = null;
  let maxText = 0;

  paragraphs.forEach(p => {
    const parent = p.parentElement;
    if (parent && parent !== document.body) {
      const text = parent.innerText.trim();
      if (text.length > maxText) {
        maxText = text.length;
        bestElement = parent;
      }
    }
  });

  if (bestElement && maxText > 500) {
    return {
      element: bestElement,
      text: bestElement.innerText.trim(),
      html: bestElement.innerHTML,
      excerpt: bestElement.innerText.trim().substring(0, 300) + '...',
    };
  }

  return null;
}

// Generate excerpt from page content
function generateExcerpt() {
  const metaDescription = document.querySelector('meta[name="description"]')?.content;
  if (metaDescription) return metaDescription;

  const firstParagraph = document.querySelector('p')?.innerText;
  if (firstParagraph) {
    return firstParagraph.substring(0, 300) + (firstParagraph.length > 300 ? '...' : '');
  }

  return document.body.innerText.substring(0, 300) + '...';
}

// Find author from meta tags or page content
function findAuthor() {
  const selectors = [
    'meta[name="author"]',
    'meta[property="article:author"]',
    'meta[name="twitter:creator"]',
  ];

  for (const selector of selectors) {
    const element = document.querySelector(selector);
    if (element?.content) return element.content;
  }

  // Try to find author in page text
  const authorElements = document.querySelectorAll('.author, .byline, [class*="author"]');
  for (const el of authorElements) {
    const text = el.innerText.trim();
    if (text && text.length < 100) return text;
  }

  return null;
}

// Find published date from meta tags
function findPublishedDate() {
  const selectors = [
    'meta[property="article:published_time"]',
    'meta[name="publishedDate"]',
    'meta[name="datePublished"]',
    'meta[property="og:published_time"]',
  ];

  for (const selector of selectors) {
    const element = document.querySelector(selector);
    if (element?.content) return element.content;
  }

  return null;
}

// Find site name from meta tags
function findSiteName() {
  const selectors = [
    'meta[property="og:site_name"]',
    'meta[name="application-name"]',
  ];

  for (const selector of selectors) {
    const element = document.querySelector(selector);
    if (element?.content) return element.content;
  }

  // Extract from hostname
  return window.location.hostname.replace(/^www\./, '');
}

// Extract tags from meta keywords or hashtags
function extractTags() {
  const tags = [];

  // Meta keywords
  const keywords = document.querySelector('meta[name="keywords"]')?.content;
  if (keywords) {
    tags.push(...keywords.split(',').map(k => k.trim()).filter(k => k));
  }

  // Hashtags in content
  const bodyText = document.body.innerText;
  const hashtags = bodyText.match(/#[\w-]+/g) || [];
  tags.push(...hashtags.map(h => h.substring(1)));

  // Remove duplicates and limit
  return [...new Set(tags)].slice(0, 10);
}

// Estimate reading time
function estimateReadingTime(text) {
  const wordsPerMinute = 200;
  const words = text.trim().split(/\s+/).length;
  const minutes = Math.ceil(words / wordsPerMinute);
  return minutes;
}

console.log('Neuravault content script loaded');
