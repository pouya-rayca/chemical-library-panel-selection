import { chromium } from "playwright-core";
import assert from "node:assert/strict";
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM });
try {
  const page = await browser.newPage({
    viewport: { width: 1200, height: 940 },
  });
  page.setDefaultTimeout(5000);
  const errors = [];
  page.on("pageerror", (err) => errors.push(err.message));
  await page.goto("http://127.0.0.1:8787");
  const metrics = page.locator(".metric strong");
  assert.equal(await metrics.nth(1).textContent(), "0.375");
  await page.getByText("Load greedy panel").click();
  assert.equal(await metrics.nth(2).textContent(), "0.621");
  assert.equal(await page.getByLabel("Include #00").isDisabled(), true);
  await page.getByLabel("Include #04").uncheck();
  assert.equal(await metrics.first().textContent(), "3 / 4");
  await page.getByLabel("Include #09").check();
  assert.equal(await metrics.first().textContent(), "4 / 4");
  await page.getByText("Apply", { exact: true }).first().click();
  await page.getByText("Load solver panel").click();
  await page.getByLabel("Threshold").fill("0.5");
  assert.equal(await metrics.nth(3).textContent(), "8");
  const download = page.waitForEvent("download");
  await page.getByText("Export analysis").click();
  assert.equal((await download).suggestedFilename(), "panel-analysis.json");
  await page
    .locator("input[type=file]")
    .setInputFiles({
      name: "invalid.json",
      mimeType: "application/json",
      buffer: Buffer.from("{}"),
    });
  await page.getByRole("alert").waitFor();
  await page.locator("input[type=file]").setInputFiles("example.json");
  await page.getByText("example.json", { exact: false }).waitFor();
  for (const width of [1200, 390]) {
    await page.setViewportSize({ width, height: 940 });
    assert.ok(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    );
  }
  assert.deepEqual(errors, []);
  console.log("Browser interactions and viewport checks passed");
} finally {
  await browser.close();
}
