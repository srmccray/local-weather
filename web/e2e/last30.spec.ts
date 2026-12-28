import { blocking, everything, signedIn } from "./models";
import { expect, test } from "./test";

test("US-0099 the history card leads with the last 30 days", async ({ page }) => {
  await signedIn(page, everything(-120));
  await page.goto("/");
  const card = page.locator(".history-card");
  await expect(card.getByRole("heading", { name: "The last year" })).toBeVisible();
  // The fixture's last 30 days hold 5 hollow days (TASK-0051).
  await expect(card.locator(".history-summary")).toHaveText(
    /^Last 30 days: [+−±]\d+°F vs normal · [\d.]+ in of rain \(normal [\d.]+ in\) · 5 days missing$/,
  );
  expect(await blocking(page)).toEqual([]);
});
