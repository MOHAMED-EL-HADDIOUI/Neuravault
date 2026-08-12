# Accessibility Audit Guide

## Overview

This guide provides instructions for conducting WCAG 2.1 Level AA accessibility audits on Neuravault and fixing common violations.

## Tools Required

1. **axe DevTools** - Browser extension for automated testing
2. **NVDA** (Windows) or **JAWS** - Screen reader testing
3. **Keyboard** - Manual keyboard navigation testing
4. **Color Contrast Analyzer** - For manual contrast checks

## Installation

### axe DevTools

```bash
# Chrome
https://chrome.google.com/webstore/detail/axe-devtools/lhdoppojpmngadmnindnejefpokejbdd

# Firefox
https://addons.mozilla.org/en-US/firefox/addon/axe-devtools/

# Edge
https://microsoftedge.microsoft.com/addons/detail/axe-devtools/kcenlimkmjjkdfcaleembgmldmnnlfkn
```

### NVDA Screen Reader (Windows)

```bash
# Download from
https://www.nvaccess.org/download/

# Install and restart computer
```

## Automated Testing with axe DevTools

### 1. Run Full Page Scan

1. Open Neuravault in browser
2. Open DevTools (F12)
3. Navigate to "axe DevTools" tab
4. Click "Scan ALL of my page"
5. Review violations by severity:
   - **Critical**: Must fix immediately
   - **Serious**: Should fix before launch
   - **Moderate**: Fix in next sprint
   - **Minor**: Fix when possible

### 2. Pages to Test

Run axe scan on each of these pages:

- [ ] `/login` - Login page
- [ ] `/signup` - Signup page
- [ ] `/dashboard` - Main dashboard
- [ ] `/vault/[id]` - Vault overview
- [ ] `/vault/[id]/search` - Search page
- [ ] `/vault/[id]/chat` - Chat interface
- [ ] `/vault/[id]/graph` - Knowledge graph
- [ ] `/vault/[id]/documents` - Document list
- [ ] `/vault/[id]/document/[id]` - Document viewer
- [ ] `/vault/[id]/tags` - Tag management
- [ ] `/vault/[id]/settings` - Vault settings
- [ ] `/settings` - User settings
- [ ] `/notifications` - Notifications page

### 3. Export Results

```bash
# In axe DevTools
1. Click "Export" button
2. Choose "CSV" or "JSON"
3. Save to: docs/accessibility/axe-results-YYYY-MM-DD.csv
```

## Common WCAG Violations & Fixes

### 1. Missing Alt Text (WCAG 1.1.1)

**Violation**: Images without alt attributes

**Fix**:
```tsx
// ❌ Bad
<img src="/logo.png" />

// ✅ Good
<img src="/logo.png" alt="Neuravault logo" />

// ✅ Decorative images
<img src="/decoration.png" alt="" role="presentation" />
```

### 2. Insufficient Color Contrast (WCAG 1.4.3)

**Violation**: Text contrast ratio < 4.5:1

**Fix**:
```css
/* ❌ Bad - Contrast ratio 3.2:1 */
.text-muted {
  color: #999999;
  background: #ffffff;
}

/* ✅ Good - Contrast ratio 4.6:1 */
.text-muted {
  color: #767676;
  background: #ffffff;
}
```

**Tool**: Use [WebAIM Contrast Checker](https://webaim.org/resources/contrastchecker/)

### 3. Missing Form Labels (WCAG 1.3.1)

**Violation**: Input fields without associated labels

**Fix**:
```tsx
// ❌ Bad
<input type="text" placeholder="Email" />

// ✅ Good
<label htmlFor="email">Email</label>
<input id="email" type="text" placeholder="you@example.com" />

// ✅ Also good (implicit label)
<label>
  Email
  <input type="text" placeholder="you@example.com" />
</label>
```

### 4. Missing Focus Indicators (WCAG 2.4.7)

**Violation**: Interactive elements have no visible focus state

**Fix**:
```css
/* ❌ Bad - Removes focus outline */
button:focus {
  outline: none;
}

/* ✅ Good - Custom focus indicator */
button:focus-visible {
  outline: 2px solid #0066cc;
  outline-offset: 2px;
}
```

### 5. Insufficient Touch Target Size (WCAG 2.5.5)

**Violation**: Buttons/links smaller than 44x44px

**Fix**:
```css
/* ❌ Bad */
.icon-button {
  width: 24px;
  height: 24px;
}

/* ✅ Good */
.icon-button {
  width: 44px;
  height: 44px;
  /* Icon can be 24px, but clickable area is 44px */
}
```

### 6. Missing ARIA Labels (WCAG 4.1.2)

**Violation**: Icon-only buttons without accessible names

**Fix**:
```tsx
// ❌ Bad
<button onClick={handleClose}>
  <X className="w-5 h-5" />
</button>

// ✅ Good
<button onClick={handleClose} aria-label="Close dialog">
  <X className="w-5 h-5" />
</button>

// ✅ Also good (with visually hidden text)
<button onClick={handleClose}>
  <X className="w-5 h-5" />
  <span className="sr-only">Close dialog</span>
</button>
```

### 7. Missing Heading Hierarchy (WCAG 1.3.1)

**Violation**: Skipping heading levels (h1 → h3)

**Fix**:
```tsx
// ❌ Bad
<h1>Dashboard</h1>
<h3>Recent Documents</h3>

// ✅ Good
<h1>Dashboard</h1>
<h2>Recent Documents</h2>
```

### 8. Non-Descriptive Link Text (WCAG 2.4.4)

**Violation**: Links with text like "click here" or "read more"

**Fix**:
```tsx
// ❌ Bad
<a href="/docs">Click here</a> to read the documentation

// ✅ Good
<a href="/docs">Read the documentation</a>
```

## Keyboard Navigation Testing

### Required Keyboard Support

Test each page for:

- [ ] **Tab**: Move focus forward
- [ ] **Shift+Tab**: Move focus backward
- [ ] **Enter**: Activate buttons/links
- [ ] **Space**: Activate buttons, toggle checkboxes
- [ ] **Escape**: Close modals/dropdowns
- [ ] **Arrow keys**: Navigate within components (dropdowns, tabs)

### Focus Management Checklist

- [ ] Focus visible on all interactive elements
- [ ] Focus order follows visual order
- [ ] Focus trapped in modals (can't tab outside)
- [ ] Focus returns to trigger after closing modal
- [ ] Skip links available for main content
- [ ] No keyboard traps (can always escape)

### Testing Procedure

```bash
# 1. Disconnect mouse
# 2. Navigate entire page using only keyboard
# 3. Document any elements that cannot be reached
# 4. Document any elements with unclear focus state
```

## Screen Reader Testing

### NVDA Keyboard Shortcuts

- **NVDA+Space**: Toggle browse/focus mode
- **H**: Next heading
- **Shift+H**: Previous heading
- **K**: Next link
- **B**: Next button
- **F**: Next form field
- **T**: Next table
- **NVDA+Down**: Read next item

### Testing Checklist

- [ ] Page title announced correctly
- [ ] Headings announced with level
- [ ] Links announced with purpose
- [ ] Buttons announced with role
- [ ] Form fields announced with labels
- [ ] Error messages announced
- [ ] Loading states announced
- [ ] Dynamic content changes announced

### ARIA Live Regions

```tsx
// For dynamic content updates
<div aria-live="polite" aria-atomic="true">
  {statusMessage}
</div>

// For urgent alerts
<div role="alert" aria-live="assertive">
  {errorMessage}
</div>
```

## Component-Specific Fixes

### Modal Dialogs

```tsx
<div
  role="dialog"
  aria-modal="true"
  aria-labelledby="dialog-title"
  aria-describedby="dialog-description"
>
  <h2 id="dialog-title">Create New Vault</h2>
  <p id="dialog-description">Enter details for your new vault</p>
  {/* Content */}
</div>
```

### Dropdown Menus

```tsx
<button
  aria-haspopup="true"
  aria-expanded={isOpen}
  onClick={toggleMenu}
>
  Menu
</button>
{isOpen && (
  <ul role="menu">
    <li role="menuitem">
      <button onClick={handleAction}>Action</button>
    </li>
  </ul>
)}
```

### Search Autocomplete

```tsx
<input
  type="text"
  role="combobox"
  aria-autocomplete="list"
  aria-expanded={showSuggestions}
  aria-controls="suggestions-list"
  aria-activedescendant={activeId}
/>
<ul id="suggestions-list" role="listbox">
  {suggestions.map(s => (
    <li key={s.id} role="option" id={s.id}>
      {s.text}
    </li>
  ))}
</ul>
```

### Loading States

```tsx
// Spinner with accessible label
<div role="status" aria-live="polite">
  <Loader2 className="animate-spin" />
  <span className="sr-only">Loading documents...</span>
</div>
```

## Accessibility Testing Checklist

### Before Launch

- [ ] All pages pass axe DevTools scan (0 critical/serious violations)
- [ ] All interactive elements keyboard accessible
- [ ] All images have alt text
- [ ] All form fields have labels
- [ ] Color contrast meets 4.5:1 ratio
- [ ] Focus indicators visible
- [ ] Touch targets minimum 44x44px
- [ ] Heading hierarchy correct
- [ ] ARIA labels on icon buttons
- [ ] Screen reader tested on key flows
- [ ] Keyboard navigation tested on all pages

### Ongoing Monitoring

- [ ] Run axe scan on every new feature
- [ ] Include accessibility in code review checklist
- [ ] Test with keyboard before merging PR
- [ ] Quarterly full accessibility audit
- [ ] User testing with assistive technology users

## Automated Testing in CI

Add to `.github/workflows/accessibility.yml`:

```yaml
name: Accessibility Tests

on: [push, pull_request]

jobs:
  a11y:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: '20'
      
      - name: Install dependencies
        run: npm ci
        working-directory: ./neuravault/frontend
      
      - name: Build
        run: npm run build
        working-directory: ./neuravault/frontend
      
      - name: Run accessibility tests
        run: npm run test:a11y
        working-directory: ./neuravault/frontend
```

## Resources

- [WCAG 2.1 Guidelines](https://www.w3.org/WAI/WCAG21/quickref/)
- [WebAIM Checklist](https://webaim.org/standards/wcag/checklist)
- [A11y Project Checklist](https://www.a11yproject.com/checklist/)
- [MDN Accessibility](https://developer.mozilla.org/en-US/docs/Web/Accessibility)
- [React Accessibility](https://react.dev/learn/accessibility)

## Support

For accessibility questions:
- Email: accessibility@neuravault.app
- Slack: #accessibility channel
