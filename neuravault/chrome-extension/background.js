/**
 * Neuravault Chrome Extension - Background Service Worker
 * Handles context menus, token refresh, and communication with content scripts
 */

// Configuration
const API_BASE_URL = 'http://localhost:8000';

// Initialize extension
chrome.runtime.onInstalled.addListener(() => {
  console.log('Neuravault extension installed');

  // Create context menus
  chrome.contextMenus.create({
    id: 'saveSelection',
    title: 'Save to Neuravault',
    contexts: ['selection'],
  });

  chrome.contextMenus.create({
    id: 'savePage',
    title: 'Save Page to Neuravault',
    contexts: ['page'],
  });

  chrome.contextMenus.create({
    id: 'saveLink',
    title: 'Save Link to Neuravault',
    contexts: ['link'],
  });
});

// Handle context menu clicks
chrome.contextMenus.onClicked.addListener((info, tab) => {
  switch (info.menuItemId) {
    case 'saveSelection':
      handleSaveSelection(info.selectionText, tab);
      break;
    case 'savePage':
      handleSavePage(tab);
      break;
    case 'saveLink':
      handleSaveLink(info.linkUrl, tab);
      break;
  }
});

// Handle save selection from context menu
async function handleSaveSelection(text, tab) {
  // Open popup with selection pre-filled
  chrome.storage.local.set({
    pendingSelection: text,
    pendingSourceUrl: tab.url,
    pendingSourceTitle: tab.title,
  });

  // Open the popup
  chrome.action.openPopup();
}

// Handle save page from context menu
async function handleSavePage(tab) {
  chrome.storage.local.set({
    pendingPage: true,
    pendingSourceUrl: tab.url,
    pendingSourceTitle: tab.title,
  });

  chrome.action.openPopup();
}

// Handle save link from context menu
async function handleSaveLink(linkUrl, tab) {
  chrome.storage.local.set({
    pendingLink: linkUrl,
    pendingSourceUrl: tab.url,
    pendingSourceTitle: tab.title,
  });

  chrome.action.openPopup();
}

// Handle messages from popup or content scripts
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.type === 'getToken') {
    getStoredToken().then(sendResponse);
    return true; // Keep channel open for async
  }

  if (message.type === 'setToken') {
    setStoredToken(message.token).then(sendResponse);
    return true;
  }

  if (message.type === 'clearToken') {
    clearStoredToken().then(sendResponse);
    return true;
  }

  if (message.type === 'refreshToken') {
    refreshAccessToken().then(sendResponse);
    return true;
  }
});

// Token management
async function getStoredToken() {
  return new Promise((resolve) => {
    chrome.storage.local.get(['neuravault_token'], (result) => {
      resolve(result.neuravault_token);
    });
  });
}

async function setStoredToken(token) {
  return new Promise((resolve) => {
    chrome.storage.local.set({ neuravault_token: token }, resolve);
  });
}

async function clearStoredToken() {
  return new Promise((resolve) => {
    chrome.storage.local.remove(['neuravault_token'], resolve);
  });
}

// Token refresh (if needed)
async function refreshAccessToken() {
  // This would be called if the token is expired
  // Implementation depends on your auth backend
  console.log('Token refresh would be called here');
  return null;
}

// Periodic cleanup
chrome.alarms.create('cleanup', { periodInMinutes: 60 });

chrome.alarms.onAlarm.addListener((alarm) => {
  if (alarm.name === 'cleanup') {
    // Clean up any pending storage
    chrome.storage.local.remove([
      'pendingSelection',
      'pendingPage',
      'pendingLink',
      'pendingSourceUrl',
      'pendingSourceTitle',
    ]);
  }
});

console.log('Neuravault background service worker initialized');
