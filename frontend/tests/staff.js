import assert from "node:assert/strict";
import { run, sign } from "./session.js";
await run(async (browser) => {
  const [admin, support, employee] = await Promise.all(
    ["admin", "support", "priya"].map((k) => sign(browser, k)),
  );
  await employee.locator("nav a[href='/tickets']").click();
  await admin.locator(".recharts-bar-rectangle").first().waitFor();
  assert.equal(await admin.locator(".recharts-pie").count(), 1);
  await admin.getByRole("button", { name: "Collapse sidebar" }).click();
  await admin.locator("nav a[href='/tickets']").click();
  for (const [p, delegate] of [
    [admin, false],
    [support, false],
    [support, true],
  ]) {
    const title = "Network issue " + Date.now();
    await p.getByText("New ticket", { exact: true }).click();
    await p.locator("[name=title]").fill(title);
    if (delegate) {
      await p.getByLabel("Requester", { exact: true }).selectOption("employee");
      await p.locator("[name=requester_code]").fill("EMP-102");
    }
    await p.locator("textarea").fill("VPN keeps disconnecting");
    await p
      .locator("dialog section, [role=dialog] [aria-live]")
      .first()
      .waitFor();
    await p.getByText("Submit ticket").click();
    await p.getByText(/INC-\d+ submitted/).waitFor();
    for (const view of delegate ? [p, employee] : [p]) {
      await view.getByPlaceholder(/Search tickets/).fill(title);
      await view
        .locator("tbody")
        .getByText(title, { exact: false })
        .first()
        .click();
      await view.getByText("Timeline", { exact: true }).waitFor();
      assert.equal(
        await view.getByText(/deadline|overdue|github|due now/i).count(),
        0,
      );
      assert.equal(await view.getByText("Start work").count(), 0);
      await view.keyboard.press("Escape");
      await view.waitForFunction(
        () => document.activeElement.matches("tbody button.link"),
        null,
        { timeout: 3500 },
      );
    }
  }
  await support.setViewportSize({ width: 768, height: 1024 });
  await support.getByLabel("Open navigation").click();
  await support.setViewportSize({ width: 1024, height: 768 });
  await support.getByPlaceholder(/Search tickets/).click();
  assert.equal(await support.locator(".work").evaluate((e) => e.inert), false);
  console.log(
    "Charts, collapse, staff creation, delegated visibility, panel focus and rotation passed",
  );
});
