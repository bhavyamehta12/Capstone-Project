import { sign, run } from "./session.js";
await run(async (b) => {
  const p = await sign(b, "priya");
  await p.getByRole("link", { name: "My equipment" }).click();
  await p
    .getByRole("row")
    .filter({ hasText: "LAP-1023" })
    .getByText("Report a problem")
    .click();
  await p.locator("[name=title]").fill("My laptop is not starting");
  await p.locator("textarea").fill("Blank screen after power on");
  await p.getByText(/A computer cannot start/).waitFor();
  await p.getByText("Submit ticket").click();
  await p.getByText(/INC-\d+ submitted/).waitFor();
  console.log("Priya report + preview passed");
});
