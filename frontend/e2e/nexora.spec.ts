import { test, expect } from "@playwright/test";

test("NEXORA end-to-end registration, dashboard, memory, and simulation flow", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("Think Beyond.").first()).toBeVisible();

  await page.getByRole("link", { name: /Launch Workspace/i }).click();
  await expect(page).toHaveURL(/\/register/);

  const uniqueEmail = `e2e-${Date.now()}@example.com`;
  await page.getByLabel("Full Name").fill("E2E Architect");
  await page.getByLabel("Work Email").fill(uniqueEmail);
  await page.getByLabel("Workspace / Organization Name").fill("E2E Org");
  await page.getByLabel(/Password/i).fill("SecurePass!2026");
  await page.getByRole("button", { name: /Create Account/i }).click();

  await expect(page).toHaveURL(/\/dashboard/);
  await expect(page.getByText(/E2E Architect/i)).toBeVisible();

  // Navigate to Memory Universe and create a memory
  await page.getByRole("link", { name: /Memory Universe/i }).click();
  await expect(page).toHaveURL(/\/memory/);
  await page.getByPlaceholder("Memory title...").fill("E2E Architecture Fact");
  await page
    .getByPlaceholder("Knowledge, preference, decision, or architectural fact...")
    .fill("NEXORA persists pgvector embeddings across PostgreSQL and SQLite.");
  await page.getByRole("button", { name: /Index Memory/i }).click();
  await expect(page.getByText("E2E Architecture Fact").first()).toBeVisible();

  // Navigate to Future Lab and run a simulation
  await page.getByRole("link", { name: /Future Lab/i }).click();
  await expect(page).toHaveURL(/\/future-lab/);
  await page.getByPlaceholder("Scenario title...").fill("E2E Growth Model");
  await page
    .getByPlaceholder("Objective & variables being simulated...")
    .fill("Compare 12-month SaaS scenarios");
  await page.getByRole("button", { name: /Run Multi-Scenario Projection/i }).click();
  await expect(page.getByText("Baseline Projection")).toBeVisible();
});
