import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AlertBanner } from "./AlertBanner";
import { Outlook } from "./Outlook";
import { UnitsProvider } from "./UnitsContext";

const fToC = (f: number) => ((f - 32) * 5) / 9;
const envelope = {
  schema: 1,
  generated_at: "2026-12-25T17:00:00Z",
  location: { label: "Greenbank, WA", latitude: 48.09, longitude: -122.58 },
  sources: [],
};
const LOWS = [34, 36, 41, 38, 35, 37, 39];
const HIGHS = [44, 46, 52, 49, 45, 47, 48];
const part = (name: string, detailed: string, icon = "rain", pop: number | null = 70) => ({
  name,
  short: "Light Rain",
  detailed,
  icon,
  pop,
});

const daily = {
  ...envelope,
  forecast: null,
  periods: [],
  days: LOWS.map((low, i) => ({
    day: `2026-12-${25 + i}`,
    temperature_min_c: fToC(low),
    temperature_max_c: fToC(HIGHS[i]),
    precip_mm: 2,
    precip_probability_max_pct: 70,
    day_period: i === 0 ? part("Christmas Day", "Rain, mainly after 10am. High near 44.") : null,
    night_period: i === 0 ? part("Friday Night", "Rain likely. Low around 36.", "rain", 91) : null,
  })),
};

const advisory = {
  id: "urn:oid:1",
  event: "Coastal Flood Advisory",
  severity: "Minor",
  urgency: "Expected",
  certainty: "Likely",
  message_type: "Alert",
  headline: "Coastal Flood Advisory issued December 25 until December 26",
  description: "* WHAT...Minor coastal flooding.",
  instruction: "Avoid driving through flooded roads.",
  area: "Admiralty Inlet",
  zones: ["WAZ558"],
  references: [],
  sent: "2026-12-25T10:00:00Z",
  onset: null,
  ends: null,
  expires: null,
};
const alerts = (list: unknown[]) => ({ ...envelope, digest: "x", alerts: list });

function serve(models: Record<string, unknown>) {
  vi.stubGlobal(
    "fetch",
    vi.fn<typeof fetch>(async (input) => {
      const name = String(input).split("/").pop() ?? "";
      return name in models
        ? new Response(JSON.stringify(models[name]), {
            headers: { "Content-Type": "application/json" },
          })
        : new Response("", { status: 404 });
    }),
  );
}

afterEach(() => {
  vi.unstubAllGlobals();
  localStorage.clear();
});

describe("US-0019 outlook", () => {
  it("puts every bar on the same 34-52 °F scale", async () => {
    serve({ "daily.json": daily });
    const { container } = render(
      <UnitsProvider>
        <Outlook />
      </UnitsProvider>,
    );
    await act(async () => {});
    expect(container.querySelector(".outlook-days")).toHaveAttribute("data-scale", "34-52");
    const bars = [...container.querySelectorAll(".outlook-bar")];
    expect(bars).toHaveLength(7);
    const at = (f: number) => ((f - 34) / 18).toFixed(3);
    bars.forEach((b, i) => {
      expect(b.getAttribute("data-left")).toBe(at(LOWS[i]));
      expect(b.getAttribute("data-width")).toBe(((HIGHS[i] - LOWS[i]) / 18).toFixed(3));
    });
    expect(screen.getByText("Today")).toBeInTheDocument();
    expect(screen.getByText("Sat")).toBeInTheDocument();
    expect(screen.getByRole("img", { name: "Light Rain" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /forecast discussion/ })).toHaveAttribute(
      "href",
      "https://forecast.weather.gov/product.php?site=SEW&issuedby=SEW&product=AFD",
    );
  });
});

describe("US-0070 day detail sheet", () => {
  async function openSat() {
    serve({ "daily.json": daily });
    render(
      <UnitsProvider>
        <Outlook />
      </UnitsProvider>,
    );
    await act(async () => {});
    const sat = screen.getByRole("button", { name: /^Sat: .*Open details$/ });
    fireEvent.click(sat);
    await act(async () => {});
    return sat;
  }

  it("opens a day with its narrative, and returns focus to the row on close", async () => {
    const sat = await openSat();
    const sheet = screen.getByRole("dialog", { name: /^Saturday, / });
    expect(sheet).toHaveAttribute("open");
    expect(within(sheet).getByText("No NWS narrative for this day yet.")).toBeInTheDocument();
    expect(within(sheet).getByText("Hourly detail starts closer to the day.")).toBeInTheDocument();
    fireEvent.click(within(sheet).getByRole("button", { name: "Close" }));
    expect(sheet).not.toHaveAttribute("open");
    expect(sat).toHaveFocus();
  });

  it("moves between days by button and arrow key, and focus returns to the day shown", async () => {
    await openSat();
    const sheet = screen.getByRole("dialog", { name: /^Saturday, / });
    fireEvent.click(within(sheet).getByRole("button", { name: "Next day" }));
    expect(sheet).toHaveAccessibleName(/^Sunday, /);
    fireEvent.keyDown(sheet, { key: "ArrowRight" });
    expect(sheet).toHaveAccessibleName(/^Monday, /);
    fireEvent.keyDown(sheet, { key: "ArrowLeft" });
    fireEvent.keyDown(sheet, { key: "ArrowLeft" });
    fireEvent.keyDown(sheet, { key: "ArrowLeft" });
    expect(sheet).toHaveAccessibleName("Friday, Dec 25");
    expect(within(sheet).getByText("Rain likely. Low around 36.")).toBeInTheDocument();
    expect(within(sheet).getByRole("button", { name: "Previous day" })).toBeDisabled();
    fireEvent.click(within(sheet).getByRole("button", { name: "Close" }));
    expect(screen.getByRole("button", { name: /^Today: / })).toHaveFocus();
  });
});

describe("US-0019 alert banner", () => {
  it("shows the advisory headline and opens the full text", async () => {
    serve({
      "alerts.json": alerts([advisory, { ...advisory, id: "2" }, { ...advisory, id: "3" }]),
    });
    render(<AlertBanner />);
    await act(async () => {});
    const banner = screen.getByRole("button", { name: /Coastal Flood Advisory/ });
    expect(banner).toHaveAttribute("data-significance", "advisory");
    // The event once, then the area; the headline repeats the event, so it is only in the dialog.
    expect(banner.textContent).not.toContain("issued");
    expect(banner).toHaveTextContent("Admiralty Inlet");
    expect(banner).toHaveTextContent("+2 more");
    expect(banner.closest("[aria-live]")).toHaveAttribute("aria-live", "polite");
    fireEvent.click(banner);
    const dialog = screen.getByRole("dialog", { name: "Active alerts" });
    expect(dialog).toHaveTextContent("Coastal Flood Advisory issued December 25");
    expect(dialog).toHaveTextContent("* WHAT...Minor coastal flooding.");
    expect(dialog).toHaveTextContent("Avoid driving through flooded roads.");
    fireEvent.click(screen.getByRole("button", { name: "Close" }));
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  it("stacks a Gale Warning above a Coastal Flood Advisory with +1 more", async () => {
    localStorage.clear();
    const gale = { ...advisory, id: "gale", event: "Gale Warning", severity: "Moderate" };
    serve({ "alerts.json": alerts([advisory, gale]) });
    const { unmount } = render(<AlertBanner />);
    await act(async () => {});
    const banner = screen.getByRole("button", { name: /^Gale Warning/ });
    expect(banner).toHaveAttribute("data-severity", "warning");
    expect(banner).toHaveTextContent("+1 more");
    expect(banner).toHaveAttribute("data-pulse", "true");
    fireEvent.click(banner);
    const items = within(screen.getByRole("dialog")).getAllByRole("article");
    expect(items.map((a) => a.getAttribute("data-severity"))).toEqual(["warning", "advisory"]);
    unmount();
    // Seen now, so the next visit does not pulse.
    render(<AlertBanner />);
    await act(async () => {});
    expect(screen.getByRole("button", { name: /^Gale Warning/ })).not.toHaveAttribute("data-pulse");
  });

  it("renders nothing but its live region without alerts", async () => {
    serve({ "alerts.json": alerts([]) });
    const { container } = render(<AlertBanner />);
    await act(async () => {});
    expect(container.querySelector(".alert-region")).toBeEmptyDOMElement();
  });
});
