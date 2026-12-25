import { act, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { UnitsProvider } from "../UnitsContext";
import { MarineCard } from "./MarineCard";

const NOW = Date.parse("2026-12-25T21:10:00Z");
const envelope = {
  schema: 1,
  generated_at: new Date(NOW).toISOString(),
  location: { label: "Greenbank, WA", latitude: 48.09, longitude: -122.58 },
  sources: [],
};
const wind = { min_ms: 5.14, max_ms: 7.72, gust_ms: null };

function marine(alerts: unknown[] = []) {
  return {
    ...envelope,
    zones: [
      {
        zone: "PZZ133",
        name: "Northern Inland Waters (Saratoga Passage)",
        issued_at: "2026-12-25T20:48:00+00:00",
        periods: [
          {
            number: 1,
            name: "Tonight",
            text: "SE wind 10 to 15 kt. Waves around 2 ft or less.",
            wind: { direction: "SE", min_kt: 10, max_kt: 15, gust_kt: null, ...wind },
            waves: { min_ft: 0, max_ft: 2, min_m: 0, max_m: 0.61 },
          },
          {
            number: 2,
            name: "Sat",
            text: "SE wind 25 to 35 kt. Waves around 3 ft.",
            wind: { direction: "SE", min_kt: 25, max_kt: 35, gust_kt: null, ...wind },
            waves: { min_ft: 3, max_ft: 3, min_m: 0.91, max_m: 0.91 },
          },
        ],
      },
      {
        zone: "PZZ134",
        name: "Admiralty Inlet",
        issued_at: "2026-12-25T20:48:00+00:00",
        periods: [
          {
            number: 1,
            name: "Tonight",
            text: "S wind 25 to 35 kt with gusts up to 45 kt. Waves 3 to 4 ft.",
            wind: { direction: "S", min_kt: 25, max_kt: 35, gust_kt: 45, ...wind },
            waves: { min_ft: 3, max_ft: 4, min_m: 0.91, max_m: 1.22 },
          },
        ],
      },
    ],
    hours: Array.from({ length: 24 }, (_, i) => ({
      time: new Date(Date.parse("2026-12-25T21:00:00Z") + i * 3_600_000).toISOString(),
      wave_height_m: 0.3 + i / 100,
      wave_period_s: 3,
      wave_dir_deg: 150,
      sst_c: 9,
      kind: "model",
    })),
    alerts,
  };
}

async function show(doc: unknown) {
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(new Date(NOW));
  vi.stubGlobal(
    "fetch",
    vi.fn<typeof fetch>(
      async () =>
        new Response(JSON.stringify(doc), { headers: { "Content-Type": "application/json" } }),
    ),
  );
  const view = render(
    <UnitsProvider>
      <MarineCard />
    </UnitsProvider>,
  );
  await act(async () => {});
  return view;
}

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
  localStorage.clear();
});

describe("US-0024 marine card", () => {
  it("shows the next period per zone, in knots and feet, with the full text", async () => {
    await show(marine());
    const east = screen.getByRole("article", { name: "Northern Inland Waters (Saratoga Passage)" });
    expect(within(east).getByText("SE 10–15 kt")).toBeInTheDocument();
    expect(within(east).getByText("Waves 2 ft or less")).toBeInTheDocument();
    expect(within(east).getByText(/SE wind 25 to 35 kt\. Waves around 3 ft\./)).toBeInTheDocument();
    const west = screen.getByRole("article", { name: "Admiralty Inlet" });
    expect(within(west).getByText("S 25–35 kt, gusts 45")).toBeInTheDocument();
    expect(within(west).getByText("Waves 3–4 ft")).toBeInTheDocument();
  });

  it("labels the model waves and sea temperature", async () => {
    await show(marine());
    expect(screen.getByText("1.0 ft")).toHaveClass("marine-wave-now");
    expect(screen.getByText("48°F")).toHaveClass("marine-sst");
    expect(screen.getByText(/Model; not for navigation/)).toBeInTheDocument();
    expect(
      screen.getByRole("img", { name: "Model wave height for the next 24 hours" }),
    ).toBeTruthy();
  });

  it("shows a small-craft advisory headline", async () => {
    await show(
      marine([
        {
          id: "urn:oid:sca",
          event: "Small Craft Advisory",
          headline: "Small Craft Advisory until December 26",
          area: "Northern Inland Waters",
          zones: ["PZZ133"],
        },
      ]),
    );
    expect(screen.getByRole("status")).toHaveTextContent(
      "Small Craft Advisory Small Craft Advisory until December 26",
    );
  });

  it("says so when there is nothing to show", async () => {
    await show({ ...envelope, zones: [], hours: [], alerts: [] });
    expect(screen.getByText("The marine forecast is unavailable right now.")).toBeInTheDocument();
  });
});
