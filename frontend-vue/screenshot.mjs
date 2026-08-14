import { chromium } from 'playwright'

const BASE = 'http://localhost:5174'
const SHOT_DIR = 'C:\\Users\\Administrator\\.local\\share\\TeleAgent\\TeleAgent的工作空间\\新房装修数字管家项目\\.temp\\screenshots'

async function main() {
  const browser = await chromium.launch({ headless: true })
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })

  // ===== 1. 首页（有项目状态）=====
  console.log('1. Navigating to /home ...')
  await page.goto(BASE + '/home', { waitUntil: 'networkidle', timeout: 30000 })
  await page.waitForTimeout(3000)
  await page.screenshot({ path: SHOT_DIR + '\\01-home-full.png', fullPage: true })
  console.log('   Screenshot: 01-home-full.png')

  // 侧边栏特写
  await page.screenshot({ path: SHOT_DIR + '\\01b-sidebar.png' })
  console.log('   Screenshot: 01b-sidebar.png')

  // 首页上方区域
  await page.evaluate(() => window.scrollTo(0, 0))
  await page.waitForTimeout(500)
  await page.screenshot({ path: SHOT_DIR + '\\01c-home-top.png' })
  console.log('   Screenshot: 01c-home-top.png')

  // 滚动到中部
  await page.evaluate(() => window.scrollTo(0, 800))
  await page.waitForTimeout(500)
  await page.screenshot({ path: SHOT_DIR + '\\01d-home-mid.png' })
  console.log('   Screenshot: 01d-home-mid.png')

  // 滚动到底部
  await page.evaluate(() => window.scrollTo(0, 1600))
  await page.waitForTimeout(500)
  await page.screenshot({ path: SHOT_DIR + '\\01e-home-bottom.png' })
  console.log('   Screenshot: 01e-home-bottom.png')

  // ===== 2. 创建项目页面 =====
  console.log('2. Navigating to /project/create ...')
  await page.goto(BASE + '/project/create', { waitUntil: 'networkidle', timeout: 30000 })
  await page.waitForTimeout(2000)
  await page.screenshot({ path: SHOT_DIR + '\\02-create-full.png', fullPage: true })
  console.log('   Screenshot: 02-create-full.png')

  // 创建项目上方
  await page.evaluate(() => window.scrollTo(0, 0))
  await page.waitForTimeout(500)
  await page.screenshot({ path: SHOT_DIR + '\\02b-create-top.png' })
  console.log('   Screenshot: 02b-create-top.png')

  // ===== 3. 侧边栏折叠状态 =====
  console.log('3. Testing sidebar collapse ...')
  await page.goto(BASE + '/home', { waitUntil: 'networkidle', timeout: 30000 })
  await page.waitForTimeout(2000)
  // 点击折叠按钮
  const foldBtn = await page.locator('.sidebar-footer').first()
  if (await foldBtn.isVisible()) {
    await foldBtn.click()
    await page.waitForTimeout(1000)
    await page.screenshot({ path: SHOT_DIR + '\\03-sidebar-collapsed.png' })
    console.log('   Screenshot: 03-sidebar-collapsed.png')
    // 展开
    await foldBtn.click()
    await page.waitForTimeout(1000)
  }

  // ===== 4. 装修记录子菜单 =====
  console.log('4. Testing submenu navigation ...')
  // 点击装修记录子菜单中的事件记录
  const eventMenu = await page.locator('a[href="/event"]').first()
  if (await eventMenu.isVisible()) {
    await eventMenu.click()
    await page.waitForTimeout(2000)
    await page.screenshot({ path: SHOT_DIR + '\\04-event-page.png' })
    console.log('   Screenshot: 04-event-page.png')
  }

  // 装修档案子菜单
  await page.goto(BASE + '/home', { waitUntil: 'networkidle', timeout: 30000 })
  await page.waitForTimeout(1000)
  const archiveMenu = await page.locator('a[href="/archive"]').first()
  if (await archiveMenu.isVisible()) {
    await archiveMenu.click()
    await page.waitForTimeout(2000)
    await page.screenshot({ path: SHOT_DIR + '\\05-archive-page.png' })
    console.log('   Screenshot: 05-archive-page.png')
  }

  // ===== 5. 移动端视图 =====
  console.log('5. Testing mobile viewport ...')
  await page.setViewportSize({ width: 375, height: 812 })
  await page.goto(BASE + '/home', { waitUntil: 'networkidle', timeout: 30000 })
  await page.waitForTimeout(3000)
  await page.screenshot({ path: SHOT_DIR + '\\06-mobile-home.png', fullPage: true })
  console.log('   Screenshot: 06-mobile-home.png')

  // 移动端创建项目
  await page.goto(BASE + '/project/create', { waitUntil: 'networkidle', timeout: 30000 })
  await page.waitForTimeout(2000)
  await page.screenshot({ path: SHOT_DIR + '\\07-mobile-create.png', fullPage: true })
  console.log('   Screenshot: 07-mobile-create.png')

  await browser.close()
  console.log('\nDone! All screenshots saved.')
}

main().catch(e => { console.error(e); process.exit(1) })
