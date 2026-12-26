import { expect, type Page } from "@playwright/test";

/** Open the profile menu, where units, theme, status and Sign out live (TASK-0061). */
export async function openProfile(page: Page) {
  await page.getByRole("button", { name: /^Profile and settings/ }).click();
  await settledMenu(page);
}

/** Wait for the menu's ease-in to finish so axe sees final colours. */
export async function settledMenu(page: Page) {
  const menu = page.getByRole("dialog", { name: "Profile and settings" });
  await menu.waitFor();
  await expect.poll(() => menu.evaluate((el) => el.getAnimations().length)).toBe(0);
}
