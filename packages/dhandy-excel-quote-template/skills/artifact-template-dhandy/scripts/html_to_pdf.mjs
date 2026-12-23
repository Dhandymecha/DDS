import fs from "node:fs";
import path from "node:path";
import process from "node:process";
import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");

function usage() {
  throw new Error("Usage: node html_to_pdf.mjs <input.html> <output.pdf> [--preview-dir <dir>]");
}

const args = process.argv.slice(2);
if (args.length < 2) usage();
const input = path.resolve(args[0]);
const output = path.resolve(args[1]);
let previewDir = null;
for (let index = 2; index < args.length; index += 1) {
  if (args[index] === "--preview-dir") {
    previewDir = path.resolve(args[index + 1] || "");
    index += 1;
  } else {
    usage();
  }
}

function playwrightCandidates() {
  const candidates = [];
  const localAppData = process.env.LOCALAPPDATA;
  if (localAppData) {
    const root = path.join(localAppData, "ms-playwright");
    if (fs.existsSync(root)) {
      const folders = fs.readdirSync(root)
        .filter((name) => /^chromium-\d+$/.test(name))
        .sort((left, right) => Number(right.split("-")[1]) - Number(left.split("-")[1]));
      for (const folder of folders) {
        candidates.push(path.join(root, folder, "chrome-win64", "chrome.exe"));
      }
    }
  }
  return candidates;
}

function findBrowser() {
  const candidates = [
    process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE,
    chromium.executablePath(),
    ...playwrightCandidates(),
    "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
    "C:/Program Files/Microsoft/Edge/Application/msedge.exe",
    "C:/Program Files/Google/Chrome/Application/chrome.exe",
    "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
  ].filter(Boolean);
  const found = candidates.find((candidate) => fs.existsSync(candidate));
  if (!found) {
    throw new Error("Chromium, Edge, or Chrome executable was not found.");
  }
  return found;
}

if (!fs.existsSync(input)) {
  throw new Error(`Input HTML does not exist: ${input}`);
}
fs.mkdirSync(path.dirname(output), { recursive: true });
if (previewDir) fs.mkdirSync(previewDir, { recursive: true });

const executablePath = findBrowser();
const browser = await chromium.launch({
  headless: true,
  executablePath,
  args: ["--font-render-hinting=none", "--disable-gpu"],
});

try {
  const context = await browser.newContext({
    viewport: { width: 1280, height: 1800 },
    deviceScaleFactor: 1.5,
  });
  const page = await context.newPage();
  await page.goto(pathToFileURL(input).href, { waitUntil: "load" });
  await page.evaluate(async () => { await document.fonts.ready; });

  const pageCount = await page.locator(".page").count();
  if (pageCount < 2) {
    throw new Error(`Expected at least 2 A4 pages, found ${pageCount}.`);
  }

  const heightStats = await page.locator(".detail-table").evaluateAll((tables) =>
    tables.map((table) => {
      const heights = [...table.querySelectorAll("tbody tr")].map((row) => row.getBoundingClientRect().height);
      return {
        rows: heights.length,
        min: heights.length ? Math.min(...heights) : 0,
        max: heights.length ? Math.max(...heights) : 0,
      };
    })
  );
  const overflowCells = await page.locator(".detail-table td").evaluateAll((cells) =>
    cells.flatMap((cell) => {
      const horizontal = cell.scrollWidth > cell.clientWidth + 1;
      const vertical = cell.scrollHeight > cell.clientHeight + 1;
      if (!horizontal && !vertical) return [];
      const row = cell.closest("tr");
      return [{
        code: row?.querySelector("td")?.textContent?.trim() || "",
        text: cell.textContent?.trim() || "",
        horizontal,
        vertical,
        clientWidth: cell.clientWidth,
        scrollWidth: cell.scrollWidth,
        clientHeight: cell.clientHeight,
        scrollHeight: cell.scrollHeight,
      }];
    })
  );
  const coverReconciliation = await page.locator(".cover-page").evaluate((cover) => {
    const lines = [...cover.querySelectorAll("[data-cover-amount]")]
      .map((row) => Number(row.getAttribute("data-cover-amount")));
    const finalSupply = Number(cover.querySelector("[data-final-supply]")?.getAttribute("data-final-supply"));
    return { lineTotal: lines.reduce((sum, value) => sum + value, 0), finalSupply, lineCount: lines.length };
  });
  if (coverReconciliation.lineTotal !== coverReconciliation.finalSupply) {
    throw new Error(`Cover total mismatch: ${coverReconciliation.lineTotal} != ${coverReconciliation.finalSupply}`);
  }
  const detail70 = await page.locator('.detail-table tr[data-code^="70."]').evaluateAll((rows) =>
    Object.fromEntries(rows.map((row) => [row.getAttribute("data-code"), Number(row.getAttribute("data-amount"))]))
  );
  for (const code of ["70.00", "70.01", "70.02"]) {
    if (!(code in detail70)) throw new Error(`Missing detail row ${code}`);
  }
  if (detail70["70.01"] + detail70["70.02"] !== detail70["70.00"]) {
    throw new Error("Detail 70 subtotal does not reconcile.");
  }

  if (previewDir) {
    const pages = page.locator(".page");
    for (let index = 0; index < pageCount; index += 1) {
      await pages.nth(index).screenshot({
        path: path.join(previewDir, `page-${index + 1}.png`),
        animations: "disabled",
      });
    }
  }

  await page.emulateMedia({ media: "print" });
  await page.pdf({
    path: output,
    format: "A4",
    preferCSSPageSize: true,
    printBackground: true,
    margin: { top: 0, right: 0, bottom: 0, left: 0 },
  });

  process.stdout.write(JSON.stringify({
    html: input,
    pdf: output,
    pages: pageCount,
    browser: executablePath,
    detailRowHeights: heightStats,
    overflowCells,
    coverReconciliation,
    detail70,
  }));
} finally {
  await browser.close();
}
