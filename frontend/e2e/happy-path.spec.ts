import { expect, test } from "@playwright/test";

// The full deterministic journey — no Ollama required (template + simulate + generate).
// Covers: instantiate template → canvas → run (human pause/resume) → generate repo.
test("template → canvas → run → generate", async ({ page }) => {
  // 1. Instantiate the Invoice Approval template.
  await page.goto("/templates");
  await expect(page.getByRole("heading", { name: /Invoice Approval System/i })).toBeVisible();
  await page
    .locator("div", { hasText: "Invoice Approval System" })
    .getByRole("button", { name: /Use template/i })
    .first()
    .click();

  // 2. Lands on the canvas with concepts rendered.
  await page.waitForURL(/\/projects\/.+\/canvas/);
  await expect(page.getByText("Invoice Extraction Worker")).toBeVisible();

  const projectUrl = page.url().replace(/\/canvas.*/, "");

  // 3. Run the workflow (simulate) and drive the human approval.
  await page.goto(`${projectUrl}/run`);
  await page.getByRole("button", { name: /Start run/i }).click();
  await expect(page.getByText(/Awaiting human/i)).toBeVisible();
  await page.getByRole("button", { name: /Approve/i }).click();
  await expect(page.getByText(/Workflow completed/i)).toBeVisible();

  // 4. Generate the standalone repository and confirm validation.
  await page.goto(`${projectUrl}/code`);
  await page.getByRole("button", { name: /Generate project/i }).click();
  await expect(page.getByText(/validated/i)).toBeVisible({ timeout: 40_000 });
  await expect(page.getByText(/smoke/i)).toBeVisible();
});
