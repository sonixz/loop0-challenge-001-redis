// Usage: node gate.js <expected_slug> <allow,list> <log.jsonl>
// Clicks "Mark stage as complete" for the expected stage only, in the owner's logged-in window.
const { chromium } = require('playwright-core');
const fs = require('fs');
const [slug, allowCsv, logFile] = process.argv.slice(2);
const allow = allowCsv.split(',');
const PAYWALL = /membership|upgrade (now|to)|subscribe (now|to (a|the|our) plan)|subscription plan|pricing|payment|credit card|vip/i;
const log = (o) => fs.appendFileSync(logFile, JSON.stringify({ utc: new Date().toISOString(), slug, ...o }) + '\n');
(async () => {
  if (!allow.includes(slug)) { console.log('BLOCKED: slug not in allow-list'); process.exit(2); }
  const b = await chromium.connectOverCDP('http://127.0.0.1:9333');
  const page = b.contexts().flatMap(c => c.pages()).find(p => p.url().includes('app.codecrafters.io'));
  if (!page) { console.log('BLOCKED: no CodeCrafters tab'); process.exit(2); }
  const want = `/courses/redis/stages/${slug}`;
  if (!page.url().includes(want)) await page.goto('https://app.codecrafters.io' + want, { waitUntil: 'domcontentloaded' });
  const button = page.getByText('Mark stage as complete', { exact: true });
  try { await button.waitFor({ timeout: 20000 }); }
  catch { await page.reload({ waitUntil: 'domcontentloaded' }); try { await button.waitFor({ timeout: 20000 }); } catch {
    log({ action: 'none', reason: 'button not found' }); console.log('BLOCKED: "Mark stage as complete" not shown'); process.exit(2); } }
  const body = await page.innerText('body');
  if (!body.includes('Tests passed!')) { log({ action: 'none', reason: 'no Tests passed! banner' }); console.log('BLOCKED: page does not say Tests passed!'); process.exit(2); }
  const m = body.match(PAYWALL);
  if (m) { log({ action: 'none', reason: `paywall wording: ${m[0]}` }); console.log(`BLOCKED: page mentions "${m[0]}"`); process.exit(2); }
  await button.click();
  await page.waitForTimeout(4000);
  if (process.env.GATE_SHOTS) await page.screenshot({ path: `${process.env.GATE_SHOTS}/gate-${slug}.png` });
  log({ action: 'clicked "Mark stage as complete"', url_path: want });
  console.log(`CLICKED: Mark stage as complete on #${slug}`);
  process.exit(0);
})().catch(e => { console.log('BLOCKED: ' + e.message.split('\n')[0]); process.exit(2); });
