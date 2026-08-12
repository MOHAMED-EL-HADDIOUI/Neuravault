# Neuravault Chrome Extension

A browser extension for saving web content directly to your Neuravault knowledge base.

## Features

- **Save Full Pages** - Clip entire web pages with automatic content extraction
- **Save Selected Text** - Highlight text and save it as a note
- **Quick Notes** - Jot down ideas while browsing
- **Smart Extraction** - Automatically extracts article content, author, publish date, and tags
- **Context Menu Integration** - Right-click to save pages, links, and selections
- **Floating Action Button** - Quick access when text is selected

## Installation

### Development Mode

1. Open Chrome and navigate to `chrome://extensions/`
2. Enable "Developer mode" in the top right
3. Click "Load unpacked"
4. Select the `chrome-extension` directory
5. The extension should now appear in your toolbar

### Production (Chrome Web Store)

*Coming soon - pending Chrome Web Store review*

## Configuration

1. Click the extension icon in your toolbar
2. Sign in directly in the popup, or open the web app login page
3. Select your default vault for saving clips
4. Start clipping!

## Usage

### Save a Full Page
1. Click the extension icon
2. Select a vault
3. Click "Save Full Page"

### Save Selected Text
1. Highlight text on any webpage
2. Click the floating "Save to Neuravault" button
3. Or right-click and select "Save to Neuravault"

### Quick Note
1. Click the extension icon
2. Click "Quick Note"
3. Type your note and save

## File Structure

```
chrome-extension/
├── manifest.json          # Extension manifest (v3)
├── popup.html             # Main popup UI
├── popup.js               # Popup logic
├── background.js          # Service worker
├── content.js             # Content script
├── content.css            # Content styles
├── icons/                 # Extension icons
│   ├── icon16.png
│   ├── icon32.png
│   ├── icon48.png
│   └── icon128.png
└── README.md              # This file
```

## API Integration

The extension communicates with the Neuravault API at:
- Development: `http://localhost:5000`
- Production: `https://api.neuravault.app`

Endpoints used:
- `GET /api/v1/auth/me` - Get current user
- `GET /api/v1/vaults/accessible` - List vaults the current user can save into
- `POST /api/v1/webclip` - Save a full page or selected text as a clipped document
- `POST /api/v1/documents/note?vault_id=...` - Create a quick note document

## Development

### Building

No build step required for development. The extension uses vanilla JavaScript.

### Testing

1. Load the extension in Chrome (see Installation)
2. Open the background page inspector for debugging
3. Check the console for logs

### Making Changes

1. Edit the source files
2. Go to `chrome://extensions/`
3. Click the refresh icon on the Neuravault extension
4. Test your changes

## Troubleshooting

### Extension not working
- Check that the API is running at the configured URL
- Verify you're logged in (click the extension icon)
- Check the background page console for errors

### Cannot save to vault
- Verify you have at least one vault created
- Check the popup console for API errors
- Ensure the backend API is accessible

### Context menu not appearing
- Reload the extension
- Refresh the page
- Check if the site restricts context menus

## License

MIT License - same as Neuravault

## Contributing

Contributions welcome! Please follow the same contribution guidelines as the main Neuravault project.
