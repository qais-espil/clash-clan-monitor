import { test, expect, Page } from "@playwright/test";

async function openDemo(page: Page) {
  await page.goto("/");
  await page.getByRole("button", { name: "Explore demo" }).click();
  await expect(page.getByRole("heading", { name: "Frostguard" })).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
}

async function screenshot(page: Page, name: string) {
  if (process.env.DOCS_SCREENSHOTS) {
    await page.mouse.move(0, 0);
    await page.screenshot({ path: "../docs/" + name + ".png", fullPage: true, animations: "disabled" });
  }
}

test("owner can browse, filter, sync and record a note", async ({ page }) => {
  await openDemo(page);
  await expect(page.getByRole("row")).toHaveCount(6);
  await screenshot(page, "dashboard");
  await page.getByRole("button", { name: "View Kairo" }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByText("Note from Atlas")).toBeVisible();
  await expect(dialog.getByText("Rejoined the clan").first()).toBeVisible();
  await screenshot(page, "player-history");
  await dialog.getByRole("button", { name: "Close profile" }).click();

  await page.getByRole("button", { name: "Sync now" }).click();
  await expect(page.getByRole("status")).toContainText("47 members synced");
  await page.getByRole("link", { name: "Members" }).click();
  await expect(page.getByRole("row")).toHaveCount(48);
  await page.getByRole("combobox").selectOption("Elder");
  await page.getByRole("textbox").fill("Kairo");
  await expect(page.getByRole("row")).toHaveCount(2);
  await page.getByRole("link", { name: "Activity" }).click();
  await page.getByRole("combobox").selectOption("left");
  await page.getByRole("textbox").fill("Zephyr");
  await page.getByRole("button", { name: /Zephyr left/ }).click();
  await expect(dialog.getByText(/Former member/)).toBeVisible();
  await dialog.getByRole("button", { name: "Add note" }).click();
  await dialog.getByRole("textbox").fill("Returning next season.");
  await dialog.getByRole("button", { name: "Save note" }).click();
  await expect(dialog.getByText("Returning next season.")).toBeVisible();
  await dialog.getByRole("button", { name: "Log kick" }).click();
  await dialog.getByRole("combobox").selectOption("Conduct");
  await dialog.getByRole("button", { name: "Save record" }).click();
  await expect(dialog.getByText("Kick recorded by Atlas · Conduct")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(dialog).not.toBeVisible();
  await page.getByRole("link", { name: /Requests/ }).click();
  await page.locator(".request").filter({ hasText: "Ember" }).getByRole("button", { name: "Approve" }).click();
  await expect(page.getByRole("button", { name: "Approve" })).toHaveCount(1);

  await page.getByRole("button", { name: "Account menu" }).click();
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByRole("heading", { name: "Welcome back" })).toBeVisible();
  await expect((await page.request.get("/api/members/current")).status()).toBe(401);
});

test("members see only their own history, including after reload", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Username").fill("Kairo");
  await page.getByPlaceholder("Enter your password").fill("demo-clan");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByText("Note from Atlas")).toBeVisible();
  await page.reload();
  await expect(page.getByText("Player history")).toBeVisible();
  await expect(page.getByRole("navigation")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Add note" })).toHaveCount(0);
  await expect((await page.request.get("/api/members/current")).status()).toBe(403);
  await expect((await page.request.get("/api/members/P8039427/history")).status()).toBe(403);
});

test("mobile navigation and profile fit a phone", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await openDemo(page);
  await screenshot(page, "mobile");
  for (const name of ["Overview", "Members", "Activity", "Requests"]) {
    await page.getByRole("link", { name: new RegExp(name) }).click();
    await expect(page.locator("nav [aria-current=page]")).toContainText(name);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  }
  await page.getByRole("button", { name: /Solstice/ }).click();
  await expect(page.getByRole("dialog").getByRole("heading", { name: "Solstice" })).toBeVisible();
});

test("a new player needs admin approval before signing in", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Request access" }).click();
  await page.getByLabel("Player tag").fill("#P8411968");
  await page.getByLabel("Username").fill("Nova");
  await page.getByPlaceholder("At least 8 characters").fill("new-player");
  await page.getByRole("button", { name: "Send request" }).click();
  await expect(page.getByRole("status")).toContainText("Request sent");
  await page.getByLabel("Username").fill("Nova");
  await page.getByPlaceholder("Enter your password").fill("new-player");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("main").getByRole("alert")).toContainText("not active");
});
