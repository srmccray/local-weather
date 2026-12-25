import { act, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { UnitToggle, UnitsProvider } from "../UnitsContext";
import { rainTotal } from "../lib/units";
import { WaterYearCard } from "./WaterYearCard";

function waterYear(withContext: boolean, missing = 0) {
  // 85 days, 14.2 in in all against 11.83 in normal: 120%.
  const n = 85;
  const total = 14.2 * 25.4;
  const normal = 11.83 * 25.4;
  return {
    water_year: 2027,
    start: "2026-10-01",
    through: "2026-12-24",
    series: Array.from({ length: n }, (_, i) => ({
      date: `d${i}`,
      cumulative_mm: (total * (i + 1)) / n,
      normal_mm: (normal * (i + 1)) / n,
      source: "cocorahs-greenbank",
    })),
    total_mm: total,
    normal_to_date_mm: normal,
    percent_of_normal: 120,
    missing_days: missing,
    sources: { "cocorahs-greenbank": 80, era5: 1, "nws-observed": 4 },
    context: withContext
      ? {
          wettest: { water_year: 1997, total_mm: 40 * 25.4 },
          driest: { water_year: 1929, total_mm: 9.5 * 25.4 },
          rank: 3,
          of: 101,
          first_year: 1896,
          last_year: 2020,
        }
      : null,
  };
}

async function show(doc: unknown) {
  vi.stubGlobal(
    "fetch",
    vi.fn<typeof fetch>(
      async () =>
        new Response(JSON.stringify(doc), { headers: { "Content-Type": "application/json" } }),
    ),
  );
  const view = render(
    <UnitsProvider>
      <UnitToggle />
      <WaterYearCard />
    </UnitsProvider>,
  );
  await act(async () => {});
  return view;
}

afterEach(() => {
  vi.unstubAllGlobals();
  localStorage.clear();
});

describe("US-0027 water year", () => {
  it("reads the total since October 1 against normal", async () => {
    await show({ water_year: waterYear(true, 2) });
    expect(screen.getByRole("heading", { name: "Water year 2027" })).toBeTruthy();
    expect(screen.getByText(/since Oct 1/)).toHaveTextContent(
      "14.2 in since Oct 1 · 120% of normal",
    );
    expect(screen.getByText(/Normal to date/)).toHaveTextContent(
      "Normal to date 11.8 in. 2 days have no rain report.",
    );
    expect(screen.getByText(/wettest of/)).toHaveTextContent(
      "3rd wettest of 101 to date. Wettest year 1997 (40.0 in), driest 1929 (9.5 in). Coupeville, 1896–2020.",
    );
    expect(screen.getByText(/^Rain from/)).toHaveTextContent(
      "Rain from CoCoRaHS Greenbank (80 days), our airport observations (4 days), ERA5 (modelled) (1 day).",
    );
    expect(screen.getByRole("img")).toHaveAccessibleName(
      "Rain since October 1: 14.2 in against a normal of 11.8 in",
    );
  });

  it("leaves out the context and missing note when there is none", async () => {
    await show({ water_year: waterYear(false) });
    expect(screen.queryByText(/wettest of/)).toBeNull();
    expect(screen.getByText(/Normal to date/)).toHaveTextContent("Normal to date 11.8 in.");
  });

  it("says so without water-year data", async () => {
    await show({});
    expect(screen.getByText("Water-year rain is unavailable right now.")).toBeTruthy();
  });

  it.each([
    [360.68, "US", "14.2 in"],
    [360.68, "Metric", "361 mm"],
    [null, "US", "—"],
  ] as const)("total %s in %s reads %s", (mm, units, text) => {
    expect(rainTotal(mm, units)).toBe(text);
  });
});
