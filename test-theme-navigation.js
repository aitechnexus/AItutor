/**
 * Theme Navigation Test
 * Tests all pages to verify uniform light theme
 */

const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

async function testThemeNavigation() {
  console.log('🚀 Starting theme navigation test...\n');
  
  const browser = await chromium.launch({ 
    headless: false,
    slowMo: 1000 
  });
  
  const context = await browser.newContext({
    viewport: { width: 1920, height: 1080 }
  });
  
  const page = await context.newPage();
  
  // Mock localStorage for authentication
  await page.addInitScript(() => {
    localStorage.setItem('token', 'mock-token-12345');
    localStorage.setItem('user', JSON.stringify({
      id: 1,
      email: 'admin@example.com',
      full_name: 'Admin User',
      role: 'super_admin',
      tenant_id: 1
    }));
  });

  const screenshotsDir = path.join(__dirname, 'theme-verification-screenshots');
  if (!fs.existsSync(screenshotsDir)) {
    fs.mkdirSync(screenshotsDir, { recursive: true });
  }

  const pages = [
    { name: 'Login', url: 'http://localhost:5173/login', waitFor: 'button:has-text("Sign In")' },
    { name: 'Dashboard', url: 'http://localhost:5173/dashboard', waitFor: 'text=Welcome back' },
    { name: 'Courses', url: 'http://localhost:5173/courses', waitFor: 'text=Courses' },
    { name: 'Tutoring Sessions', url: 'http://localhost:5173/tutoring-sessions', waitFor: 'text=Available Courses' },
    { name: 'Tutorial Page', url: 'http://localhost:5173/tutorial/1/1', waitFor: 'text=Course Content' },
    { name: 'Avatar Studio', url: 'http://localhost:5173/avatar-studio', waitFor: 'text=Avatar Studio' },
    { name: 'Super Admin', url: 'http://localhost:5173/super-admin', waitFor: 'text=Super Admin' },
    { name: 'User Management', url: 'http://localhost:5173/users', waitFor: 'text=User Management' },
    { name: 'Billing', url: 'http://localhost:5173/billing', waitFor: 'text=Billing' },
    { name: 'Account Settings', url: 'http://localhost:5173/settings', waitFor: 'text=Account Settings' },
  ];

  const results = [];

  for (const pageInfo of pages) {
    try {
      console.log(`📄 Testing: ${pageInfo.name}`);
      await page.goto(pageInfo.url, { waitUntil: 'networkidle', timeout: 10000 });
      
      // Wait for page to load
      try {
        await page.waitForSelector(pageInfo.waitFor, { timeout: 5000 });
      } catch (e) {
        console.log(`   ⚠️  Selector not found, continuing...`);
      }
      
      // Check for light theme indicators
      const bodyBg = await page.evaluate(() => {
        const body = document.body;
        const computed = window.getComputedStyle(body);
        return computed.backgroundColor;
      });
      
      // Take screenshot
      const screenshotPath = path.join(screenshotsDir, `${pageInfo.name.toLowerCase().replace(/\s+/g, '-')}.png`);
      await page.screenshot({ path: screenshotPath, fullPage: true });
      
      const isLightTheme = bodyBg.includes('rgb(249, 250, 251)') || // gray-50
                          bodyBg.includes('rgb(255, 255, 255)') ||  // white
                          bodyBg.includes('rgb(243, 244, 246)');    // gray-100
      
      results.push({
        page: pageInfo.name,
        url: pageInfo.url,
        backgroundColor: bodyBg,
        isLightTheme,
        screenshot: screenshotPath
      });
      
      console.log(`   ✅ Background: ${bodyBg}`);
      console.log(`   📸 Screenshot saved: ${screenshotPath}\n`);
      
    } catch (error) {
      console.log(`   ❌ Error: ${error.message}\n`);
      results.push({
        page: pageInfo.name,
        url: pageInfo.url,
        error: error.message
      });
    }
  }

  await browser.close();

  // Generate report
  console.log('\n' + '='.repeat(60));
  console.log('📊 THEME VERIFICATION REPORT');
  console.log('='.repeat(60) + '\n');
  
  const lightThemePages = results.filter(r => r.isLightTheme).length;
  const totalPages = results.filter(r => !r.error).length;
  
  console.log(`✅ Light Theme Pages: ${lightThemePages}/${totalPages}`);
  console.log(`📁 Screenshots saved to: ${screenshotsDir}\n`);
  
  results.forEach(result => {
    if (result.error) {
      console.log(`❌ ${result.page}: ${result.error}`);
    } else {
      const status = result.isLightTheme ? '✅' : '❌';
      console.log(`${status} ${result.page}: ${result.backgroundColor}`);
    }
  });
  
  console.log('\n' + '='.repeat(60));
  
  // Save JSON report
  const reportPath = path.join(screenshotsDir, 'theme-report.json');
  fs.writeFileSync(reportPath, JSON.stringify(results, null, 2));
  console.log(`\n📄 Full report saved to: ${reportPath}`);
}

testThemeNavigation().catch(console.error);
