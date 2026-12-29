import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ThemeProvider } from "../ThemeContext";
import { UnitsProvider } from "../UnitsContext";
import { TideCard } from "./TideCard";

// 2026-12-26 12:00 UTC: between the 08:00 low and the 15:25 king high.
const NOW = Date.parse("2026-12-26T12:00:00Z");
const envelope = {
  schema: 1,
  generated_at: new Date(NOW).toISOString(),
  location: { label: "Greenbank, WA", latitude: 48.09, longitude: -122.58 },
  sources: [],
};

function tides(surge: number) {
  return {
    ...envelope,
    station: "9447883",
    king_threshold_m: 3.964,
    extremes: [
      { time: "2026-12-26T02:10:00Z", height_m: 2.4, kind: "high", king: false },
      { time: "2026-12-26T08:00:00Z", height_m: 1.0, kind: "low", king: false },
      { time: "2026-12-26T15:25:00Z", height_m: 4.154, kind: "high", king: true },
      { time: "2026-12-27T00:30:00Z", height_m: -0.5, kind: "low", king: false },
      { time: "2026-12-27T16:06:00Z", height_m: 4.093, kind: "high", king: true },
    ],
    water_level: {
      station: "9444900",
      latest: {
        time: new Date(NOW - 10 * 60_000).toISOString(),
        observed_m: 2.0 + surge,
        predicted_m: 2.0,
        surge_m: surge,
      },
      series: [],
    },
  };
}

const flood = {
  id: "urn:oid:cf",
  event: "Coastal Flood Advisory",
  severity: "Minor",
  urgency: "Expected",
  certainty: "Likely",
  message_type: "Alert",
  headline: "Coastal Flood Advisory until December 27",
  description: "* WHAT...Minor coastal flooding at high tide.",
  instruction: "Do not drive through flooded roads.",
  area: "Admiralty Inlet",
  zones: ["WAZ558"],
  references: [],
  sent: null,
  onset: null,
  ends: null,
  expires: null,
};

async function show(models: Record<string, unknown>) {
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(new Date(NOW));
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
  const view = render(
    <UnitsProvider>
      <ThemeProvider>
        <TideCard />
      </ThemeProvider>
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

describe("US-0021 tide card", () => {
  it("labels the king tide", async () => {
    const { container } = await show({ "tides.json": tides(0.02) });
    const kings = container.querySelectorAll('.tide-list li[data-king="true"]');
    expect(kings).toHaveLength(2);
    expect(kings[0]).toHaveTextContent("High King tide Sat, Dec 26 7:25 AM, 13.6 ft");
    expect(container.querySelector(".chart-labels .tide-king")?.textContent).toBe(
      "King tide 7:25 AM",
    );
  });

  it("puts the now marker on the curve, rising", async () => {
    await show({ "tides.json": tides(0.02) });
    // 4 h after the 1.0 m low, 7 h 25 min between it and the 4.154 m high.
    const phase = (Math.PI * 4) / (7 + 25 / 60);
    const expected = (1.0 + 4.154) / 2 + ((1.0 - 4.154) / 2) * Math.cos(phase);
    const ft = (Math.round(expected * 3.28084 * 10) / 10).toFixed(1);
    expect(screen.getByText(`${ft} ft and rising`)).toBeInTheDocument();
    expect(screen.getByRole("img", { name: new RegExp(`Now ${ft} ft and rising`) })).toBeTruthy();
  });

  it("flags an active Coastal Flood alert and opens its text", async () => {
    await show({
      "tides.json": tides(0.02),
      "alerts.json": { ...envelope, digest: "d", alerts: [flood] },
    });
    fireEvent.click(screen.getByRole("button", { name: "Coastal Flood" }));
    const dialog = screen.getByRole("dialog", { name: "Coastal flood alert" });
    expect(dialog).toHaveTextContent("Minor coastal flooding at high tide.");
  });

  it("shows the surge and draws the with-surge curve when it is large enough", async () => {
    const { container } = await show({ "tides.json": tides(0.27) });
    expect(
      screen.getByText(/Running 0.9 ft above predicted at Port Townsend, 10 min ago/),
    ).toBeInTheDocument();
    expect(container.querySelector(".tide-surge")).not.toBeNull();
  });

  it("omits the with-surge curve for a small surge", async () => {
    const { container } = await show({ "tides.json": tides(0.05) });
    expect(container.querySelector(".tide-surge")).toBeNull();
    expect(screen.queryByRole("button", { name: "Coastal Flood" })).toBeNull();
  });
});
