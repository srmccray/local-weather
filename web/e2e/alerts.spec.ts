import { expect, test, type Page } from "./test";
import { alertsJson, blocking, everything, signedIn } from "./models";

type Alerts = ReturnType<typeof alertsJson>;

function withGale(): Alerts {
  const doc = alertsJson();
  const ends = new Date(Date.now() + 26 * 3_600_000).toISOString();
  doc.alerts.push({
    ...doc.alerts[0],
    id: "urn:oid:gale",
    event: "Gale Warning",
    severity: "Moderate",
    headline: "Gale Warning issued for Admiralty Inlet",
    ends: ends as unknown as null,
  });
  return doc;
}

async function load(page: Page, alerts: Alerts) {
  await signedIn(page, { ...everything(-120), "alerts.json": alerts });
  await page.goto("/");
  await expect(page.locator(".hero-temp")).toBeVisible();
}

test.describe("US-0071 calmer freshness and severity alerts", () => {
  test("several alerts stack by severity", async ({ page }) => {
    await load(page, withGale());
    const banner = page.locator(".alert-banner");
    await expect(banner).toHaveAttribute("data-severity", "warning");
    await expect(banner).toContainText("Gale Warning");
    // 26 h ahead is "tomorrow" before 22:00 local and a weekday after it. alertClock drops
    // ":00" on the hour ("12 PM").
    await expect(banner).toContainText(
      /until (\d{1,2}(:\d{2})? (AM|PM) tomorrow|[A-Z][a-z]+day \d{1,2}(:\d{2})? (AM|PM))/,
    );
    await expect(banner).toContainText("+1 more");
    // New on this first visit: one pulse. After a reload it is seen, so none.
    await expect(banner).toHaveAttribute("data-pulse", "true");
    await page.reload();
    await expect(page.locator(".alert-banner")).not.toHaveAttribute("data-pulse", "true");
    await banner.click();
    const dialog = page.getByRole("dialog", { name: "Active alerts" });
    await expect(dialog.locator("article").first()).toHaveAttribute("data-severity", "warning");
    expect(await blocking(page)).toEqual([]);
  });

  test("no pulse animates under reduced motion", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await load(page, withGale());
    await expect(page.locator(".alert-banner")).toHaveAttribute("data-pulse", "true");
    expect(
      await page.evaluate(
        () =>
          document
            .getAnimations()
            .filter((a) => (a as CSSAnimation).animationName === "alert-pulse").length,
      ),
    ).toBe(0);
  });

  test("freshness is quiet and explains itself on request", async ({ page }) => {
    await page.addInitScript(() => localStorage.setItem("lw.theme", "Night"));
    await load(page, alertsJson());
    const why = page.getByRole("button", { name: "About this reading" });
    await why.click();
    await expect(page.getByText(/closest station with a recent observation/)).toBeVisible();
    expect(await blocking(page)).toEqual([]);
    await page.keyboard.press("Escape");
    await expect(why).toHaveAttribute("aria-expanded", "false");
    await expect(why).toBeFocused();
  });
});
