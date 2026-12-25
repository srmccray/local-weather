import { act, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Hero } from "../Hero";
import { UnitsProvider } from "../UnitsContext";
import { temperatureDelta } from "../lib/units";
import { ClimateCard } from "./ClimateCard";

const f = (deg: number) => ((deg - 32) * 5) / 9;
const envelope = {
  schema: 1,
  generated_at: "2026-12-25T05:00:00Z",
  location: { label: "Greenbank, WA", latitude: 48.09, longitude: -122.58 },
  sources: [],
};

function climate(observedHighF: number | null, newRecord: "high" | "low" | null = null) {
  const normalHigh = f(46);
  return {
    ...envelope,
    date: "2026-12-24",
    station: { id: "USC00451783", name: "Coupeville", period: "1895–2020" },
    normal: { tmax_c: normalHigh, tmin_c: f(36), precip_mm: 5 },
    records: {
      high: { value_c: f(55), year: 1934, tied: false },
      low: { value_c: f(12), year: 1990, tied: true },
      years: 124,
    },
    observed: {
      tmax_c: observedHighF === null ? null : f(observedHighF),
      tmin_c: f(34),
      station: "KNUW",
    },
    departure_high_c: observedHighF === null ? null : f(observedHighF) - normalHigh,
    departure_low_c: f(34) - f(36),
    new_record: newRecord,
    month: Array.from({ length: 24 }, (_, i) => ({
      date: `2026-12-${String(i + 1).padStart(2, "0")}`,
      tmax_c: i === 5 ? null : 9,
      tmin_c: 3,
      tmean_c: null,
      precip_mm: 0,
      gust_ms: null,
      hdd: 20,
      cdd: 0,
      normal_tmax_c: 8,
      normal_tmin_c: 2,
      normal_precip_mm: 5,
      anomaly_c: 1,
      sources: {
        temperature: {
          source: i === 23 ? "nws-observed" : "era5",
          station: "x",
          kind: i === 23 ? "observed" : "modelled",
        },
        precip: null,
      },
    })),
  };
}

const now = {
  ...envelope,
  primary: "KNUW",
  station_names: { KNUW: "Whidbey NAS" },
  stations: {
    KNUW: {
      source: "nws:KNUW",
      station: "KNUW",
      observed_at: "2026-12-25T04:53:00Z",
      temperature_c: 10,
      dewpoint_c: 5,
      humidity_pct: 80,
      wind_speed_ms: 4,
      wind_gust_ms: null,
      wind_dir_deg: 200,
      pressure_hpa: 1005,
      sea_level_pressure_hpa: 1006,
      visibility_m: 16000,
      precip_last_hour_mm: 0,
      description: "Cloudy",
      qc: {},
      revision: 1,
    },
  },
  today: {
    high_c: f(52),
    low_c: f(34),
    precip_mm: 0,
    pressure_tendency_hpa: 0,
    pressure_trend: "steady",
  },
};

async function show(ui: React.ReactNode, models: Record<string, unknown>) {
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(new Date("2026-12-25T05:00:00Z"));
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
  const view = render(<UnitsProvider>{ui}</UnitsProvider>);
  await act(async () => {});
  return view;
}

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
  localStorage.clear();
});

describe("US-0026 normals and records", () => {
  it("shows the departure from normal as a hero chip", async () => {
    await show(<Hero />, { "now.json": now, "climate.json": climate(52) });
    expect(screen.getByText(/\+6°F vs normal/)).toHaveTextContent("High +6°F vs normal");
    expect(screen.getAllByText(/vs normal/)).toHaveLength(1);
  });

  it("leaves the chips out without climate data", async () => {
    await show(<Hero />, { "now.json": now });
    expect(screen.queryByText(/vs normal/)).toBeNull();
  });

  it("celebrates a broken record", async () => {
    await show(<ClimateCard />, { "climate.json": climate(57, "high") });
    expect(screen.getByRole("status")).toHaveTextContent("New record high (old: 55°F, 1934)");
  });

  it("lists the normal and records with the station and period", async () => {
    const { container } = await show(<ClimateCard />, { "climate.json": climate(50) });
    expect(screen.queryByRole("status")).toBeNull();
    expect(screen.getByText("Normal").nextSibling).toHaveTextContent("46°F / 36°F");
    expect(screen.getByText("Record").nextSibling).toHaveTextContent(
      "55°F (1934) / 12°F (1990, tied)",
    );
    expect(screen.getByText(/Coupeville, 1895–2020/)).toBeInTheDocument();
    expect(
      screen.getByRole("img", { name: "December: daily highs and lows against the normal range" }),
    ).toBeTruthy();
    const bars = container.querySelectorAll(".climate-bar");
    expect(bars).toHaveLength(23);
    expect(container.querySelector('[data-date="2026-12-24"]')?.getAttribute("data-kind")).toBe(
      "observed",
    );
    expect(container.querySelector(".climate-band")).not.toBeNull();
  });

  it.each([
    [f(52) - f(46), "US", "+6°F"],
    [-2 / 1.8, "US", "−2°F"],
    [0.2, "US", "±0°F"],
    [3.33, "Metric", "+3°C"],
    [-0.6, "Metric", "−1°C"],
    [null, "US", "—"],
  ] as const)("delta %s in %s reads %s", (c, units, text) => {
    expect(temperatureDelta(c, units)).toBe(text);
  });
});
