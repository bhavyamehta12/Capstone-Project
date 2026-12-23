import { run, sign } from "./session.js";
import assert from "node:assert/strict";
await run(async (b) => {
  const p = await sign(b, "admin");
  await p.getByText("In repair", { exact: true }).first().click();
  await p.getByText("PRI-501").first().waitFor();
  await p.getByRole("link", { name: "Reports" }).click();
  await p.getByText("Average resolution").waitFor();
  await p.locator("input[type=date]").first().fill("2100-01-01");
  await p.getByText("No results for these dates.").first().waitFor();
  const dl = p.waitForEvent("download");
  await p.getByText("Export CSV").click();
  assert.equal((await dl).suggestedFilename(), "tickets.csv");
  await p.getByRole("link", { name: "Activity log" }).click();
  await p.getByText("Sign In", { exact: true }).first().waitFor();
  console.log("metric drilldown, filtered reports, CSV, audit OK");
});
