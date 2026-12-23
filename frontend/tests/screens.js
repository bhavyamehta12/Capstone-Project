import { run, sign, base } from "./session.js";
import fs from "node:fs";
import { fileURLToPath } from "node:url";
import assert from "node:assert/strict";
const dir = fileURLToPath(new URL("../../.local/screens/", import.meta.url));
fs.mkdirSync(dir, { recursive: true });
await run(async (browser) => {
  const issues = [];
  async function capture(p, name) {
    await p.waitForTimeout(300);
    for (const width of [1920,1440,1024,768,390]) {
      await p.setViewportSize({ width, height: width === 390 ? 844 : 900 });
      await p.waitForTimeout(80);
      if (
        await p.evaluate(
          () => document.documentElement.scrollWidth > window.innerWidth,
        )
      )
        issues.push(name + width);
      await p.screenshot({ path: dir + name + "-" + width + ".png" });
    }
    await p.setViewportSize({ width: 1440, height: 900 });
  }
  const login = await browser.newPage();
  await login.goto(base);
  await login.getByText("Welcome back").waitFor();
  await capture(login, "login");
  for (const [role, pages] of Object.entries({
    admin: ["", "tickets", "assets", "team", "reports", "activity", "profile"],
    support: ["", "assets","profile"],
    priya: ["", "tickets", "assets","profile", "tickets?new="],
  })) {
    const p = await sign(browser, role);
    for (const path of pages) {
      if (path)
        await p.goto(base + "/" + path, { waitUntil: "domcontentloaded" });
      await p.locator(".profile").waitFor();
      await p
        .getByText("Loading…", { exact: true })
        .first()
        .waitFor({ state: "hidden" });
      await capture(
        p,
        role + "-" + path.split("?")[0] + (path.includes("?") ? "-new" : ""),
      );
      if (
        role === "admin" &&
        (path === "tickets" || path === "assets" || path === "team")
      ) {
        await p.locator("tbody button.link").first().click();
        await p.getByRole("dialog").waitFor();
        await capture(p, path + "-detail");
        await p.keyboard.press("Escape");
        await p.getByRole("dialog").waitFor({ state: "hidden" });
      }
    }
  }
  console.log(fs.readdirSync(dir).length, "screens, overflow:", issues);
  assert.deepEqual(issues, []);
});
