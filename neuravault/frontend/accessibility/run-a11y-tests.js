/**
 * Automated Accessibility Testing with axe-core
 * Tests all pages for WCAG 2.1 Level AA compliance
 */

const { chromium } = require('playwright');
const { injectAxe, checkA11y, getViolations } = require('@axe-core/playwright');
const fs = require('fs');
const path = require('path');
const chalk = require('chalk');

const BASE_URL = process.env.BASE_URL || 'http://localhost:3000';
const CI_MODE = process.argv.includes('--ci');

// Build a full page URL from the allowlisted relative path.
// Rejects anything that is not a plain relative path to prevent SSRF.
function buildPageUrl(path) {
  if (typeof path !== 'string' || !path.startsWith('/')) {
    throw new Error(`Refusing to navigate to non-relative path: ${path}`);
  }
  if (path.includes('://') || path.includes('..')) {
    throw new Error(`Refusing to navigate to unsafe path: ${path}`);
  }
  return `${BASE_URL}${path}`;
}

// Pages to test
const PAGES_TO_TEST = [
  { name: 'Home', url: '/' },
  { name: 'Login', url: '/login' },
  { name: 'Signup', url: '/signup' },
  { name: 'Dashboard', url: '/dashboard', requiresAuth: true },
  { name: 'Vault Search', url: '/vault/test-vault-id/search', requiresAuth: true },
  { name: 'Vault Chat', url: '/vault/test-vault-id/chat', requiresAuth: true },
  { name: 'Vault Documents', url: '/vault/test-vault-id/documents', requiresAuth: true },
  { name: 'Settings', url: '/settings', requiresAuth: true },
];

// axe-core configuration
const AXE_CONFIG = {
  runOnly: {
    type: 'tag',
    values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']
  },
  rules: {
    // Customize rules if needed
    'color-contrast': { enabled: true },
    'html-has-lang': { enabled: true },
    'landmark-one-main': { enabled: true },
    'page-has-heading-one': { enabled: true },
    'region': { enabled: true },
  }
};

async function login(page) {
  // buildPageUrl() allowlist-validates the path (rejects non-relative, ://, ..)
  // nosemgrep javascript.playwright.security.audit.playwright-goto-injection.playwright-goto-injection
  await page.goto(buildPageUrl('/login'));
  await page.fill('input[name="email"]', process.env.TEST_USER_EMAIL || 'test@example.com');
  await page.fill('input[name="password"]', process.env.TEST_USER_PASSWORD || 'TestPassword123!');
  await page.click('button[type="submit"]');
  await page.waitForURL('**/dashboard', { timeout: 10000 });
}

async function testPage(page, pageInfo) {
  console.log(chalk.blue(`\nTesting: ${pageInfo.name}`));
  console.log(chalk.gray(`URL: ${pageInfo.url}`));

  try {
    // Navigate to page (path is validated against the allowlist)
    // buildPageUrl() allowlist-validates the path (rejects non-relative, ://, ..)
    // nosemgrep javascript.playwright.security.audit.playwright-goto-injection.playwright-goto-injection
    await page.goto(buildPageUrl(pageInfo.url), { waitUntil: 'networkidle' });

    // Inject axe-core
    await injectAxe(page);

    // Run accessibility checks
    const results = await page.evaluate(async (config) => {
      return await window.axe.run(config);
    }, AXE_CONFIG);

    // Process results
    const violations = results.violations;

    if (violations.length === 0) {
      console.log(chalk.green(`✓ No accessibility violations found`));
      return { page: pageInfo.name, violations: [] };
    } else {
      console.log(chalk.red(`✗ Found ${violations.length} violation(s):`));

      violations.forEach((violation, index) => {
        console.log(chalk.yellow(`\n  ${index + 1}. ${violation.id}`));
        console.log(chalk.gray(`     Impact: ${violation.impact}`));
        console.log(chalk.gray(`     Description: ${violation.description}`));
        console.log(chalk.gray(`     Help: ${violation.helpUrl}`));
        console.log(chalk.gray(`     Affected elements: ${violation.nodes.length}`));

        violation.nodes.forEach((node, nodeIndex) => {
          console.log(chalk.gray(`       ${nodeIndex + 1}. ${node.html.substring(0, 100)}...`));
        });
      });

      return { page: pageInfo.name, violations };
    }
  } catch (error) {
    console.log(chalk.red(`✗ Error testing page: ${error.message}`));
    return { page: pageInfo.name, error: error.message };
  }
}

async function generateReport(results) {
  const reportDir = path.join(__dirname, 'accessibility-report');
  if (!fs.existsSync(reportDir)) {
    fs.mkdirSync(reportDir, { recursive: true });
  }

  // Generate JSON report
  const jsonReport = {
    timestamp: new Date().toISOString(),
    baseUrl: BASE_URL,
    summary: {
      totalPages: results.length,
      pagesWithViolations: results.filter(r => r.violations && r.violations.length > 0).length,
      totalViolations: results.reduce((sum, r) => sum + (r.violations?.length || 0), 0),
    },
    results
  };

  fs.writeFileSync(
    path.join(reportDir, 'report.json'),
    JSON.stringify(jsonReport, null, 2)
  );

  // Generate HTML report
  const htmlReport = `
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Accessibility Test Report</title>
  <style>
    body { font-family: system-ui, -apple-system, sans-serif; max-width: 1200px; margin: 0 auto; padding: 20px; }
    h1 { color: #1a1a1a; }
    .summary { background: #f5f5f5; padding: 20px; border-radius: 8px; margin: 20px 0; }
    .summary-item { display: inline-block; margin-right: 30px; }
    .summary-label { font-weight: bold; }
    .page-result { border: 1px solid #ddd; border-radius: 8px; padding: 20px; margin: 20px 0; }
    .page-result.pass { border-color: #22c55e; background: #f0fdf4; }
    .page-result.fail { border-color: #ef4444; background: #fef2f2; }
    .violation { background: white; border-left: 4px solid #ef4444; padding: 15px; margin: 10px 0; }
    .violation-header { font-weight: bold; color: #dc2626; }
    .impact { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 12px; font-weight: bold; }
    .impact.critical { background: #dc2626; color: white; }
    .impact.serious { background: #f97316; color: white; }
    .impact.moderate { background: #eab308; color: black; }
    .impact.minor { background: #3b82f6; color: white; }
    .node { background: #f9fafb; padding: 10px; margin: 5px 0; border-radius: 4px; font-family: monospace; font-size: 12px; }
  </style>
</head>
<body>
  <h1>Accessibility Test Report</h1>
  <div class="summary">
    <div class="summary-item">
      <span class="summary-label">Total Pages:</span> ${jsonReport.summary.totalPages}
    </div>
    <div class="summary-item">
      <span class="summary-label">Pages with Violations:</span> ${jsonReport.summary.pagesWithViolations}
    </div>
    <div class="summary-item">
      <span class="summary-label">Total Violations:</span> ${jsonReport.summary.totalViolations}
    </div>
    <div class="summary-item">
      <span class="summary-label">Tested:</span> ${new Date(jsonReport.timestamp).toLocaleString()}
    </div>
  </div>

  ${results.map(result => `
    <div class="page-result ${result.violations && result.violations.length > 0 ? 'fail' : 'pass'}">
      <h2>${result.page}</h2>
      ${result.error ? `<p style="color: #dc2626;">Error: ${result.error}</p>` : ''}
      ${result.violations && result.violations.length > 0 ? `
        <p><strong>${result.violations.length} violation(s) found:</strong></p>
        ${result.violations.map(v => `
          <div class="violation">
            <div class="violation-header">
              ${v.id}
              <span class="impact ${v.impact}">${v.impact.toUpperCase()}</span>
            </div>
            <p>${v.description}</p>
            <p><a href="${v.helpUrl}" target="_blank">Learn more</a></p>
            <p><strong>Affected elements (${v.nodes.length}):</strong></p>
            ${v.nodes.map(node => `
              <div class="node">${node.html}</div>
            `).join('')}
          </div>
        `).join('')}
      ` : '<p style="color: #22c55e;">✓ No violations found</p>'}
    </div>
  `).join('')}
</body>
</html>
  `;

  fs.writeFileSync(
    path.join(reportDir, 'report.html'),
    htmlReport
  );

  console.log(chalk.green(`\n✓ Reports generated in ${reportDir}`));
}

async function runTests() {
  console.log(chalk.bold('\n🔍 Running Accessibility Tests\n'));
  console.log(chalk.gray(`Base URL: ${BASE_URL}`));
  console.log(chalk.gray(`CI Mode: ${CI_MODE}\n`));

  const browser = await chromium.launch({ headless: CI_MODE });
  const context = await browser.newContext();
  const page = await context.newPage();

  const results = [];
  let needsAuth = false;

  for (const pageInfo of PAGES_TO_TEST) {
    if (pageInfo.requiresAuth && !needsAuth) {
      await login(page);
      needsAuth = true;
    }

    const result = await testPage(page, pageInfo);
    results.push(result);
  }

  await browser.close();

  // Generate reports
  await generateReport(results);

  // Print summary
  const totalViolations = results.reduce((sum, r) => sum + (r.violations?.length || 0), 0);
  const pagesWithViolations = results.filter(r => r.violations && r.violations.length > 0).length;

  console.log(chalk.bold('\n📊 Summary:'));
  console.log(chalk.gray(`Total pages tested: ${results.length}`));
  console.log(chalk.gray(`Pages with violations: ${pagesWithViolations}`));
  console.log(chalk.gray(`Total violations: ${totalViolations}`));

  // Exit with error code if violations found in CI mode
  if (CI_MODE && totalViolations > 0) {
    console.log(chalk.red('\n✗ Accessibility tests failed'));
    process.exit(1);
  } else if (totalViolations > 0) {
    console.log(chalk.yellow('\n⚠ Accessibility violations found (not failing in dev mode)'));
  } else {
    console.log(chalk.green('\n✓ All accessibility tests passed'));
  }
}

runTests().catch(error => {
  console.error(chalk.red('Fatal error:'), error);
  process.exit(1);
});
