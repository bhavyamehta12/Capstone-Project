import { chromium } from "playwright";
import fs from "node:fs";
import assert from "node:assert/strict";
const browser = await chromium.launch({ channel: "chrome" });
const dir = new URL("../../.local/screens/", import.meta.url);
const creds = JSON.parse(
  fs.readFileSync(new URL("../../.local/dev-accounts.json", import.meta.url)),
);
try {
  for (const role of ["admin", "support", "priya"]) {
    const p = await browser.newPage({ viewport: { width: 1440, height: 900 } });
    p.setDefaultTimeout(12000);
    await p.goto("http://127.0.0.1:5173/");
    await p.locator("[name=email]").fill(creds[role].email);
    await p.locator("[name=password]").fill(creds[role].password);
    await p.getByRole("button", { name: "Sign in", exact: true }).click();
    await p.getByText("Live", { exact: true }).first().waitFor();
    await p.locator("tbody tr").first().waitFor();
    if (role === "admin") {
      await p.locator(".recharts-bar-rectangle").first().waitFor();
      await p.locator(".recharts-pie").first().waitFor();
      await p.getByText("Priority queue").waitFor();
    }
    await p.evaluate(() => document.fonts.ready);
    await p.screenshot({
      path: dir.pathname.slice(1) + "dev-" + role + ".png",
    });
    if (role === "priya") await p.getByText("LAP-1023").waitFor();
    assert.equal(await p.getByRole("alert").count(), 0);
    await p.locator(".profile").click();
    await p.getByText("Sign out").click();
    await p.getByText("Welcome back").waitFor();
    console.log(role, "DEV dashboard, WebSocket, logout OK");
  }
} finally {
  await browser.close();
}
