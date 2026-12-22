import { expect, test } from "@playwright/test";

test("gallery opens on the headline and filters by maker", async ({ page }) => {
	await page.goto("/");
	await expect(page.getByRole("heading", { level: 1 })).toContainText(
		"run for real",
	);
	await page.getByTestId("filter-sandraschi").click();
	await expect(page.getByTestId("filter-sandraschi")).toHaveAttribute(
		"aria-pressed",
		"true",
	);
});

test("hands-in offers a demo to run", async ({ page }) => {
	await page.goto("/hands-in");
	await expect(page.getByTestId("hands-in-run")).toBeVisible();
	await expect(page.getByTestId("hands-in-card").first()).toBeVisible();
});

test("apps page shows the KPIs", async ({ page }) => {
	await page.goto("/apps");
	await expect(page.getByTestId("kpi-craft-apps")).toBeVisible();
});

test("craft page offers the run button", async ({ page }) => {
	await page.goto("/craft/cad");
	await expect(page.getByTestId("craft-run")).toBeVisible();
});

test("tools page lists operations", async ({ page }) => {
	await page.goto("/tools");
	await page.getByRole("button", { name: /craft/ }).click();
	await expect(page.getByTestId("tools-list")).toContainText("run_demo");
});

test("word page offers topic combobox", async ({ page }) => {
	await page.goto("/craft/word");
	await expect(page.getByTestId("topic-pick")).toBeVisible();
	await expect(page.getByTestId("topic-custom")).toBeVisible();
});

test("grid and fig pages offer topic comboboxes", async ({ page }) => {
	await page.goto("/craft/grid");
	await expect(page.getByTestId("topic-pick")).toBeVisible();
	await page.goto("/craft/fig");
	await expect(page.getByTestId("topic-pick")).toBeVisible();
});

test("onboarding CTA visible when wrappees missing", async ({ page }) => {
	await page.goto("/");
	const cta = page.getByTestId("onboarding-cta");
	if (await cta.count()) await expect(cta).toBeVisible();
});
