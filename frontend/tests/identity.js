import { sign, run } from "./session.js";
await run(async (b) => {
  const p = await sign(b, "admin");
  await p.reload();
  await p.getByRole("link", { name: "Team" }).click();
  await p.getByLabel(/Search team/).fill("Priya");
  await p.getByText("Priya Sharma").first().waitFor();
  await p.locator(".profile").click();
  await p.getByText("Sign out").click();
  await p.getByText("Welcome back").waitFor();
  console.log("Login, reload, team, logout OK");
});
