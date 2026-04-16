/**
 * Neuravault Chrome Extension - Popup Script
 * Handles authentication, vault selection, and content saving
 */

// Configuration
const API_BASE_URL = 'http://localhost:8000'; // Change for production
const APP_URL = 'http://localhost:3000';

// State
let currentUser = null;
let currentVault = null;
let userVaults = [];
let selectedText = '';

// DOM Elements
const authSection = document.getElementById('auth-section');
const mainSection = document.getElementById('main-section');
const statusSection = document.getElementById('status-section');
const successSection = document.getElementById('success-section');
const errorSection = document.getElementById('error-section');
const noteModal = document.getElementById('note-modal');

const vaultSelect = document.getElementById('vault-select');
const btnSavePage = document.getElementById('btn-save-page');
const btnSaveSelection = document.getElementById('btn-save-selection');
const btnSaveNote = document.getElementById('btn-save-note');
const btnLogin = document.getElementById('btn-login');
const btnLogout = document.getElementById('link-logout');

// Initialize
async function init() {
  // Check for stored token
  const token = await getStoredToken();
  if (token) {
    await loadUserData(token);
  } else {
    showAuthSection();
  }

  // Check for selected text from content script
  chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    if (message.type === 'selection') {
      selectedText = message.text;
      btnSaveSelection.disabled = !selectedText;
    }
  });

  // Request selected text from current tab
  requestSelectedText();
}

// Request selected text from content script
async function requestSelectedText() {
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (tab?.id) {
      chrome.tabs.sendMessage(tab.id, { type: 'getSelection' });
    }
  } catch (e) {
    console.log('Could not request selection:', e);
  }
}

// Token Storage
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

// API Calls
async function apiRequest(endpoint, options = {}) {
  const token = await getStoredToken();
  const url = `${API_BASE_URL}/api/v1${endpoint}`;

  const response = await fetch(url, {
    ...options,
    headers: {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json',
      ...options.headers,
    },
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
    throw new Error(error.detail || `HTTP ${response.status}`);
  }

  return response.json();
}

// User Data
async function loadUserData(token) {
  try {
    showStatus('Loading...');

    // Get current user
    const user = await apiRequest('/auth/me');
    currentUser = user;

    // Get user vaults
    const vaults = await apiRequest(`/vaults/user/${user.id}`);
    userVaults = vaults.vaults || [];

    populateVaultSelector();
    showMainSection();
  } catch (e) {
    console.error('Failed to load user data:', e);
    await clearStoredToken();
    showAuthSection();
  }
}

function populateVaultSelector() {
  vaultSelect.innerHTML = '<option value="" disabled selected>Select a vault...</option>';

  userVaults.forEach(vault => {
    const option = document.createElement('option');
    option.value = vault.id;
    option.textContent = vault.name;
    vaultSelect.appendChild(option);
  });

  // Select first vault if only one exists
  if (userVaults.length === 1) {
    vaultSelect.value = userVaults[0].id;
    currentVault = userVaults[0];
  }
}

// UI Sections
function showAuthSection() {
  hideAllSections();
  authSection.classList.remove('hidden');
}

function showMainSection() {
  hideAllSections();
  mainSection.classList.remove('hidden');
}

function showStatus(text) {
  hideAllSections();
  document.getElementById('status-text').textContent = text;
  statusSection.classList.remove('hidden');
}

function showSuccess(message) {
  hideAllSections();
  document.getElementById('success-message').textContent = message;
  successSection.classList.remove('hidden');
}

function showError(message) {
  hideAllSections();
  document.getElementById('error-message').textContent = message;
  errorSection.classList.remove('hidden');
}

function hideAllSections() {
  authSection.classList.add('hidden');
  mainSection.classList.add('hidden');
  statusSection.classList.add('hidden');
  successSection.classList.add('hidden');
  errorSection.classList.add('hidden');
  noteModal.classList.add('hidden');
}

// Save Actions
async function saveFullPage() {
  const vaultId = vaultSelect.value;
  if (!vaultId) {
    alert('Please select a vault first');
    return;
  }

  try {
    showStatus('Saving page...');

    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });

    // Execute script to get page content
    const results = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      func: () => {
        return {
          title: document.title,
          url: window.location.href,
          content: document.body.innerText,
        };
      },
    });

    const pageData = results[0].result;

    // Create document via API
    await apiRequest('/documents/url', {
      method: 'POST',
      body: JSON.stringify({
        url: pageData.url,
        vault_id: vaultId,
        title: pageData.title,
      }),
    });

    showSuccess(`Saved "${pageData.title.substring(0, 50)}..."`);
  } catch (e) {
    console.error('Failed to save page:', e);
    showError(e.message || 'Failed to save page');
  }
}

async function saveSelection() {
  if (!selectedText) {
    alert('No text selected. Please select text on the page first.');
    return;
  }

  const vaultId = vaultSelect.value;
  if (!vaultId) {
    alert('Please select a vault first');
    return;
  }

  try {
    showStatus('Saving selection...');

    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });

    await apiRequest('/documents/note', {
      method: 'POST',
      body: JSON.stringify({
        content: selectedText,
        title: `Selection from ${tab.title}`,
        vault_id: vaultId,
      }),
    });

    showSuccess('Selection saved as note');
  } catch (e) {
    console.error('Failed to save selection:', e);
    showError(e.message || 'Failed to save selection');
  }
}

async function saveNote() {
  const vaultId = vaultSelect.value;
  if (!vaultId) {
    alert('Please select a vault first');
    return;
  }

  const noteText = document.getElementById('note-text').value.trim();
  if (!noteText) {
    alert('Please enter a note');
    return;
  }

  try {
    noteModal.classList.add('hidden');
    showStatus('Saving note...');

    await apiRequest('/documents/note', {
      method: 'POST',
      body: JSON.stringify({
        content: noteText,
        title: 'Quick Note',
        vault_id: vaultId,
      }),
    });

    document.getElementById('note-text').value = '';
    showSuccess('Note saved successfully');
  } catch (e) {
    console.error('Failed to save note:', e);
    showError(e.message || 'Failed to save note');
  }
}

// Auth
async function login() {
  // Open login page in new tab
  chrome.tabs.create({ url: `${APP_URL}/login` });
  window.close();
}

async function logout() {
  await clearStoredToken();
  currentUser = null;
  currentVault = null;
  userVaults = [];
  showAuthSection();
}

// Event Listeners
document.addEventListener('DOMContentLoaded', init);

btnLogin.addEventListener('click', login);
btnLogout.addEventListener('click', logout);
btnSavePage.addEventListener('click', saveFullPage);
btnSaveSelection.addEventListener('click', saveSelection);
btnSaveNote.addEventListener('click', () => noteModal.classList.remove('hidden'));

document.getElementById('btn-cancel-note').addEventListener('click', () => {
  noteModal.classList.add('hidden');
});

document.getElementById('btn-save-note-confirm').addEventListener('click', saveNote);

document.getElementById('btn-close').addEventListener('click', () => {
  window.close();
});

document.getElementById('btn-retry').addEventListener('click', () => {
  showMainSection();
});

vaultSelect.addEventListener('change', (e) => {
  const vaultId = e.target.value;
  currentVault = userVaults.find(v => v.id === vaultId);
});

document.getElementById('link-settings').addEventListener('click', (e) => {
  e.preventDefault();
  chrome.tabs.create({ url: `${APP_URL}/settings` });
  window.close();
});
