const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const assert = require("node:assert/strict");
const { chromium } = require(process.argv[2]);
(async () => {
  const browser = await chromium.launch({ channel: "msedge", headless: true });
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    const review = path.resolve("outputs/ocr/review/index.html");
    await page.goto(pathToFileURL(review).href);
    assert.match(await page.locator("#count").innerText(), /101 pages.*202 candidate/);
    assert.equal(await page.locator("article").count(), 2);
    assert.equal(await page.locator("article .decision").count(), 2);
    assert.match(await page.locator("#summary").innerText(), /202 first-pass regions checked/);
    await page.locator("#pages").selectOption("TECH-01-p0052");
    assert.match(await page.locator("#page").innerText(), /30% side lap/);
    await page.waitForFunction(() => document.querySelector("canvas")?.width !== 300);
    await page.locator("#filter").selectOption("blank");
    assert.equal(await page.locator("#pages option").count(), 8);
    assert.match(await page.locator("#page").innerText(), /Visually checked/);
    await page.locator("#filter").selectOption("sample");
    assert.equal(await page.locator("#pages option").count(), 8);
    assert.equal(errors.length, 0, errors.join("\n"));
    const summary = JSON.parse(fs.readFileSync("outputs/ocr/review/regions.json", "utf8")).summary;
    console.log("Verified browser view, scan crops, review filters and", summary.pages, "page records.");
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });

