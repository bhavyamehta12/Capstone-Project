import { run, sign } from "./session.js";
import assert from "node:assert/strict";
await run(async (browser) => {
  const a = await sign(browser, "admin");
  const confirm=()=>a.getByRole("button",{name:"Confirm",exact:true}).click();
  await a.getByRole("link", { name: "Inventory" }).click();
  const tag = "QA-" + Date.now();
  await a.getByText("Add asset", { exact: true }).click();
  for (const [k, v] of Object.entries({
    tag,
    brand: "Test",
    model: "Book",
    serial: tag,
    purchased: "2025-01-15",
  }))
    await a.locator("[name=" + k + "]").fill(v);
  await a.getByText("Save asset").click();
  await a.getByPlaceholder("Search equipment…").fill(tag);
  const open = () => a.getByText(tag, { exact: true }).first().click();
  await open();
  await a.getByText("Assign", { exact: true }).click();
  await a
    .locator("[name=employee_id]")
    .selectOption({ label: "Priya Sharma · EMP-102" });
  await a.getByText("Confirm assignment").click();
  await confirm();
  await a.getByRole("dialog").waitFor({ state: "hidden" });
  await open();
  await a.getByText("Return", { exact: true }).click();
  await a.locator("select[name=status]").selectOption("UNDER_REPAIR");
  await a.getByText("Record return").click();
  await confirm();
  await a.getByRole("dialog").waitFor({ state: "hidden" });
  await open();
  await a.getByText("Edit or repair").click();
  await a.locator("select[name=status]").selectOption("RETIRED");
  await a.getByText("Save asset").click();
  await confirm();
  await a.getByRole("dialog").waitFor({ state: "hidden" });
  await a.locator("tbody").getByText("Retired").waitFor();
  assert.equal(await a.getByRole("alert").count(), 0);
  console.log("Create, assign, return into repair, retire passed");
});
