import { chromium } from "playwright";
const b = await chromium.launch({ channel: "chrome" });
try {
  const page = await b.newPage();
  await page.goto("http://127.0.0.1:5174/diagnostics");
  await page.getByText("PostgreSQL connected").waitFor({ timeout: 10000 });
  console.log("browser -> Vite -> FastAPI -> PostgreSQL connected");
  await page.route("**/api/health/ready", (route) =>
    route.fulfill({ status: 503, json: { detail: "Database unavailable" } }),
  );
  await page.getByText("Retry").click();
  await page.getByText("Database unavailable").waitFor();
  await page.unrouteAll();
  await page.getByText("Retry").click();
  await page.getByText("PostgreSQL connected").waitFor();
  console.log("503 + retry verified");
} finally {
  await b.close();
}
