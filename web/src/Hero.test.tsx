import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Hero } from "./Hero";
import { UnitToggle, UnitsProvider } from "./UnitsContext";

const NOW = new Date("2026-12-25T20:00:00Z");

function nowJson(minutesOld: number) {
  const observedAt = new Date(NOW.getTime() - minutesOld * 60_000).toISOString();
  return {
    schema: 1,
    generated_at: NOW.toISOString(),
    location: { label: "Greenbank, WA", latitude: 48.09, longitude: -122.58 },
    sources: [],
    primary: "K0S9",
    station_names: { K0S9: "Port Townsend" },
    stations: {
      K0S9: {
        source: "nws:K0S9",
        station: "K0S9",
        observed_at: observedAt,
        temperature_c: 8.3,
        dewpoint_c: 5,
        humidity_pct: 80,
        wind_speed_ms: 4,
        wind_gust_ms: 9,
        wind_dir_deg: 200,
        pressure_hpa: 1005,
        sea_level_pressure_hpa: 1006,
        visibility_m: 16000,
        precip_last_hour_mm: 0.5,
        description: "Light Rain",
        qc: {},
        revision: 1,
      },
    },
    today: {
      high_c: 9,
      low_c: 4,
      precip_mm: 3.3,
      pressure_tendency_hpa: -2.4,
      pressure_trend: "falling",
    },
  };
}

function serve(doc: unknown) {
  vi.stubGlobal(
    "fetch",
    vi.fn<typeof fetch>(
      async () =>
        new Response(JSON.stringify(doc), {
          headers: { "Content-Type": "application/json" },
        }),
    ),
  );
}

async function show() {
  vi.useFakeTimers({ toFake: ["Date"] });
  vi.setSystemTime(NOW);
  render(
    <UnitsProvider>
      <UnitToggle />
      <Hero />
    </UnitsProvider>,
  );
  await act(async () => {});
}

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
  localStorage.clear();
});

describe("US-0017 current-conditions hero", () => {
  it("shows the latest observation with provenance", async () => {
    serve(nowJson(12));
    await show();
    expect(await screen.findByLabelText("Temperature 47°F")).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("Port Townsend · 12 min ago");
    // The quiet style: no "stale" word, and the explanation stays closed until asked for.
    expect(screen.getByRole("status")).not.toHaveTextContent("stale");
    const why = screen.getByRole("button", { name: "About this reading" });
    expect(why).toHaveAttribute("aria-expanded", "false");
    fireEvent.click(why);
    expect(why).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByText(/the closest station with a recent observation/)).toBeVisible();
    fireEvent.keyDown(document, { key: "Escape" });
    expect(why).toHaveAttribute("aria-expanded", "false");
    expect(why).toHaveFocus();
    expect(screen.getByRole("status").closest(".freshness")).toHaveAttribute("data-state", "fresh");
    expect(screen.getByText("Light Rain")).toBeInTheDocument();
    expect(
      screen.getByRole("img", {
        name: /Wind from the S at 9 mph, gusting 20 mph/,
      }),
    ).toBeInTheDocument();
    expect(screen.getByText("29.71 inHg")).toBeInTheDocument();
    expect(screen.getByLabelText(", falling")).toBeInTheDocument();
    expect(screen.getByText("48°F / 39°F")).toBeInTheDocument();
    expect(screen.getByText("0.13 in")).toBeInTheDocument();
  });

  it("flags stale data in the warning style and announces it", async () => {
    serve(nowJson(180));
    await show();
    const chip = await screen.findByRole("status");
    expect(chip.closest(".freshness")).toHaveAttribute("data-state", "stale");
    expect(chip).toHaveTextContent("Port Townsend · 3 h ago stale");
  });

  it("switches to Metric and keeps it after a reload", async () => {
    serve(nowJson(5));
    await show();
    fireEvent.click(screen.getByRole("button", { name: "Metric" }));
    expect(await screen.findByLabelText("Temperature 8°C")).toBeInTheDocument();
    expect(screen.getByText(/S 4 m\/s/)).toBeInTheDocument();
    expect(localStorage.getItem("lw.units")).toBe("Metric");
  });

  it("says when there are no observations yet", async () => {
    serve({ ...nowJson(5), primary: null, stations: {} });
    await show();
    expect(await screen.findByText("No observations yet.")).toBeInTheDocument();
  });
});
