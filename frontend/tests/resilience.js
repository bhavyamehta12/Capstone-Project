import { run, sign, base, accounts } from "./session.js";
import assert from "node:assert/strict";
await run(async (b) => {
  const p = await sign(b, "priya");
  await p.getByRole("link", { name: "My tickets" }).click();
  await p
    .getByPlaceholder("Search tickets…")
    .fill("nothing-found-" + Date.now());
  await p.getByText(/No matches/).waitFor();
  await p.getByText("Clear filters").click();
  await p.getByText("Report a problem").click();
  await p.keyboard.press("Escape");
  await p.getByRole("dialog").waitFor({ state: "hidden" });
  await p.waitForFunction(
    () => document.activeElement.textContent.trim() === "Report a problem",
    null,
    { timeout: 2500 },
  );
  await p.goto(base + "/team");
  await p.getByText(/access denied/).waitFor();
  await p.addInitScript(() => {
    const Socket = window.WebSocket;
    window.WebSocket = class extends Socket {
      constructor(...args) {
        super(...args);
        window.testSocket = this;
      }
    };
  });
  await p.goto(base + "/tickets");
  await p.getByText("Live", { exact: true }).waitFor();
  await p.context().setOffline(true);
  await p.evaluate(() => window.testSocket.close());
  await p.getByText("Reconnecting").waitFor({ timeout: 30000 });
  await p.context().setOffline(false);
  await p.getByText("Live", { exact: true }).waitFor();
  await p.route("**/api/tickets", (r) =>
    r.fulfill({ status: 409, json: { detail: "Stale record" } }),
  );
  await p.getByText("Report a problem").click();
  await p.locator("[name=title]").fill("x".repeat(100));
  await p.locator("textarea").fill("description");
  await p.getByText("Submit ticket").click();
  await p.getByText("Stale record").waitFor();
  assert.equal(await p.locator("textarea").inputValue(), "description");
  await p.keyboard.press("Escape");
  await p.context().clearCookies();
  await p.reload();
  await p.getByText("Welcome back").waitFor();
  await p.locator("[name=email]").fill(accounts.priya.email);
  await p.locator("[name=password]").fill("wrong-" + Date.now());
  await p.getByRole("button", { name: "Sign in", exact: true }).click();
  await p.getByText("Email or password is incorrect").waitFor();
  console.log(
    "No results, Escape, focus restoration, forbidden, reconnect, stale draft, session loss and wrong password passed",
  );
});
