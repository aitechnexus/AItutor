import { chromium } from 'playwright';
import path from 'path';
import fs from 'fs';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

async function captureScreenshots() {
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({
    viewport: { width: 1920, height: 1080 },
  });
  const page = await context.newPage();

  // Create screenshots directory
  const screenshotsDir = path.join(__dirname, 'screenshots');
  if (!fs.existsSync(screenshotsDir)) {
    fs.mkdirSync(screenshotsDir, { recursive: true });
  }

  const baseURL = 'http://localhost:4173';

  try {
    console.log('Starting screenshot capture...');

    // 1. Landing Page
    console.log('Capturing Landing Page...');
    await page.goto(baseURL, { waitUntil: 'networkidle' });
    await page.waitForTimeout(3000);
    await page.screenshot({ path: path.join(screenshotsDir, '01-landing-page.png'), fullPage: true });

    // 2. Login Page
    console.log('Capturing Login Page...');
    await page.goto(`${baseURL}/login`, { waitUntil: 'networkidle' });
    await page.waitForTimeout(2000);
    await page.screenshot({ path: path.join(screenshotsDir, '02-login-page.png'), fullPage: true });

    // Set up authentication by injecting auth state into localStorage
    console.log('Setting up authentication...');
    await page.evaluate(() => {
      const authState = {
        state: {
          user: {
            id: '123e4567-e89b-12d3-a456-426614174000',
            email: 'admin@momteach.com',
            full_name: 'Admin User',
            role: 'admin',
            tenant_id: '123e4567-e89b-12d3-a456-426614174001',
          },
          token: 'mock-jwt-token',
          tokenExpiry: Date.now() + 3600000, // 1 hour from now
          isAuthenticated: true,
        },
        version: 0,
      };
      localStorage.setItem('auth-storage', JSON.stringify(authState));
    });

    // 3. Dashboard
    console.log('Capturing Dashboard...');
    await page.goto(`${baseURL}/dashboard`, { waitUntil: 'networkidle' });
    await page.waitForTimeout(3000);
    await page.screenshot({ path: path.join(screenshotsDir, '03-dashboard.png'), fullPage: true });

    // 4. Course Creation
    console.log('Capturing Course Creation...');
    await page.goto(`${baseURL}/courses/new`, { waitUntil: 'networkidle' });
    await page.waitForTimeout(2000);
    await page.screenshot({ path: path.join(screenshotsDir, '04-course-creation.png'), fullPage: true });

    // 5. Tutorial Page
    console.log('Capturing Tutorial Page...');
    await page.goto(`${baseURL}/tutorial`, { waitUntil: 'networkidle' });
    await page.waitForTimeout(2000);
    await page.screenshot({ path: path.join(screenshotsDir, '05-tutorial-page.png'), fullPage: true });

    // 6. AI Usage Dashboard
    console.log('Capturing AI Usage Dashboard...');
    await page.goto(`${baseURL}/ai-usage`, { waitUntil: 'networkidle' });
    await page.waitForTimeout(2000);
    await page.screenshot({ path: path.join(screenshotsDir, '06-ai-usage-dashboard.png'), fullPage: true });

    // 7. User Management
    console.log('Capturing User Management...');
    await page.goto(`${baseURL}/users`, { waitUntil: 'networkidle' });
    await page.waitForTimeout(2000);
    await page.screenshot({ path: path.join(screenshotsDir, '07-user-management.png'), fullPage: true });

    // 8. Tenant Management
    console.log('Capturing Tenant Management...');
    await page.goto(`${baseURL}/tenant`, { waitUntil: 'networkidle' });
    await page.waitForTimeout(2000);
    await page.screenshot({ path: path.join(screenshotsDir, '08-tenant-management.png'), fullPage: true });

    // 9. Billing Page
    console.log('Capturing Billing Page...');
    await page.goto(`${baseURL}/billing`, { waitUntil: 'networkidle' });
    await page.waitForTimeout(2000);
    await page.screenshot({ path: path.join(screenshotsDir, '09-billing-page.png'), fullPage: true });

    // 10. Account Settings
    console.log('Capturing Account Settings...');
    await page.goto(`${baseURL}/settings`, { waitUntil: 'networkidle' });
    await page.waitForTimeout(2000);
    await page.screenshot({ path: path.join(screenshotsDir, '10-account-settings.png'), fullPage: true });

    // Update to superadmin for Super Admin page
    console.log('Updating to superadmin role...');
    await page.evaluate(() => {
      const authState = JSON.parse(localStorage.getItem('auth-storage'));
      authState.state.user.role = 'superadmin';
      localStorage.setItem('auth-storage', JSON.stringify(authState));
    });

    // 11. Super Admin
    console.log('Capturing Super Admin...');
    await page.goto(`${baseURL}/super-admin`, { waitUntil: 'networkidle' });
    await page.waitForTimeout(2000);
    await page.screenshot({ path: path.join(screenshotsDir, '11-super-admin.png'), fullPage: true });

    console.log('All screenshots captured successfully!');
    console.log(`Screenshots saved to: ${screenshotsDir}`);

  } catch (error) {
    console.error('Error capturing screenshots:', error);
  } finally {
    await browser.close();
  }
}

captureScreenshots();
