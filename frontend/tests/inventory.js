import { run, sign } from "./session.js";
await run(async (b) => {
  const p = await sign(b, "admin");
  await p.getByRole("link", { name: "Inventory" }).click();
  await p
    .getByRole("searchbox")
    .or(p.getByPlaceholder("Search equipment…"))
    .first()
    .fill("LAP-1023");
  await p.getByText("LAP-1023").first().click();
  await p.getByText("Custody history").waitFor();
  await p.getByText("Reassign", { exact: true }).click();
  await p.locator('select[name="employee_id"]').waitFor();
  await p.keyboard.press("Escape");
  await p.getByRole("dialog").waitFor({ state: "hidden" });
  await p.locator("nav a[href='/team']").click();
  await p.getByLabel(/Search team/).fill("Priya");
  await p
    .locator("tbody button.link")
    .filter({ hasText: "Priya Sharma" })
    .first()
    .click();
  await p.getByText("See in inventory").click();
  await p.locator("tbody").getByText("LAP-1023", { exact: true }).waitFor();
  await p.locator("th button").first().click();
  await p.locator("th[aria-sort=descending]").waitFor();
  console.log(
    "inventory search, history, employee options, team drilldown and sorting OK",
  );
});
