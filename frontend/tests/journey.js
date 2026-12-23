import { run, sign } from "./session.js";
import assert from "node:assert/strict";
await run(async (browser) => {
  const [p, a, s, x] = await Promise.all(
    ["priya", "admin", "support", "sam"].map((k) => sign(browser, k)),
  );
  for (const w of [a, s, p, x])
    await w.getByText("Live", { exact: true }).first().waitFor();
  const events = [];
  x.on("websocket", (socket) =>
    socket.on("framereceived", ({ payload }) =>
      events.push(JSON.parse(payload)),
    ),
  );
  await x.reload();
  await x.getByText("Live", { exact: true }).first().waitFor();
  const title = "Laptop not starting " + Date.now();
  await p.getByRole("link", { name: "My equipment" }).click();
  await p
    .getByRole("row")
    .filter({ hasText: "LAP-1023" })
    .getByText("Report a problem")
    .click();
  await p.locator("[name=title]").fill(title);
  await p.locator("textarea").fill("My laptop is not starting");
  await p.getByText("Submit ticket").click();
  await p.getByRole("dialog").waitFor({state:"hidden"});
  await p.getByPlaceholder("Search tickets…").fill(title);
  await p.locator('tbody').getByText(title, { exact: false }).first().click();
  await a.getByRole("link", { name: "Tickets", exact: true }).click();
  await a.getByPlaceholder("Search tickets…").fill(title);
  await a.locator('tbody').getByText(title, { exact: false }).first().click();
  await a.getByText("Route ticket").click();
  await a
    .locator("[name=assigned_to]")
    .selectOption({ label: "Arjun Rao · IT-101" });
  await a.getByText("Assign ticket").click();
  await s.getByPlaceholder("Search tickets…").fill(title)
  await s.locator('tbody').getByText(title, { exact: false }).first().click();
  await s.getByText("Start work").click();
  await s.getByText("Resolve ticket").click();
  for(const name of ["resolution_summary","problem_identified","work_performed","solution_applied"]) await s.locator("[name="+name+"]").fill("Replaced faulty charger");
  await s.getByText("Confirm resolution").click();
  await p.getByText("Close ticket").waitFor();

  await p.getByText("Close ticket").click();
  await p.getByRole("button",{name:"Confirm",exact:true}).click();
  await p.getByText("Resolution confirmed by employee").waitFor();
  assert.equal(events.filter((e) => e.type === "ticket.changed").length, 0);
  console.log(
    "Live report, route, start, resolve, employee close, second employee excluded",
  );
});
