import { chromium } from "playwright";
import fs from "node:fs";
export const base = "http://127.0.0.1:5174";
export const accounts = JSON.parse(
  fs.readFileSync(new URL("../../.local/qa-accounts.json", import.meta.url)),
);
export async function sign(browser, key) {
  const p = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  p.setDefaultTimeout(30000);
  p.on("pageerror", (e) => console.log("Browser error:", e.message));
  await p.goto(base, { waitUntil: "domcontentloaded" });
  await p.locator("[name=email]").fill(accounts[key].email);
  await p.locator("[name=password]").fill(accounts[key].password);
  await p.getByRole("button", { name: "Sign in", exact: true }).click();
  await p.locator(".profile").waitFor();
  return p;
}
export async function run(test) {
  const b = await chromium.launch({ channel: "chrome" });
  try {
    await test(b);
  } finally {
    await b.close();
  }
}
