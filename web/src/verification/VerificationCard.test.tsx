import { act, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { UnitToggle, UnitsProvider } from "../UnitsContext";
import { VerificationCard } from "./VerificationCard";
import { pendingVerification, rankedVerification } from "./fixture";

async function show(doc: unknown, status = 200) {
  vi.stubGlobal(
    "fetch",
    vi.fn<typeof fetch>(
      async () =>
        new Response(status === 200 ? JSON.stringify(doc) : "", {
          status,
          headers: { "Content-Type": "application/json" },
        }),
    ),
  );
  const view = render(
    <UnitsProvider>
      <UnitToggle />
      <VerificationCard />
    </UnitsProvider>,
  );
  await act(async () => {});
  return view;
}

afterEach(() => {
  vi.unstubAllGlobals();
  localStorage.clear();
});

describe("US-0059 who forecasts my house best", () => {
  it("names the lowest MAE at 24 h with its bias in the owner's units", async () => {
    await show({ schema: 1, ...rankedVerification() });
    expect(screen.getByText(/^Best at 24 h/)).toHaveTextContent(
      "Best at 24 h: ECMWF, off by 1.1°F on average (runs 0.4°F warm)",
    );
    const table = screen.getByRole("table", { name: /temperature error/ });
    const heads = within(table)
      .getAllByRole("columnheader")
      .map((h) => h.textContent);
    expect(heads).toEqual(["Source", "24 h", "48 h", "72 h"]);
    const rows = within(table).getAllByRole("row").slice(1);
    expect(rows.map((r) => within(r).getByRole("rowheader").textContent)).toEqual([
      "ECMWF",
      "NWS",
      "GFS/HRRR",
    ]);
    expect(rows[0]).toHaveTextContent("1.1°F ▲, runs 0.4°F warm best");
    expect(rows[1]).toHaveTextContent("1.4°F ▼, runs 0.9°F cool");
    expect(rows[2]).toHaveTextContent("— n = 10");
    expect(screen.getByRole("img", { name: "NWS: 18% better than the usual chance" })).toBeTruthy();
    expect(
      screen.getByRole("img", { name: "Open-Meteo best match: 5% worse than the usual chance" }),
    ).toBeTruthy();
    expect(screen.getByText(/Scored against/)).toHaveTextContent(
      "Scored against KPAE, KNUW, 2026-12-26 to 2027-03-26 (88 of about 90 days). A model, not a guarantee.",
    );
    await act(async () => screen.getByRole("button", { name: "Metric" }).click());
    expect(screen.getByText(/^Best at 24 h/)).toHaveTextContent(
      "Best at 24 h: ECMWF, off by 0.6°C on average (runs 0.2°C warm)",
    );
  });

  it("says scoring needs more data after only 12 days", async () => {
    await show({ schema: 1, ...pendingVerification() });
    expect(screen.getByText("Scoring needs more data: 12 of about 90 days so far")).toBeTruthy();
    expect(screen.queryByRole("img")).toBeNull();
  });

  it("explains itself before the first nightly run", async () => {
    await show(null, 404);
    expect(screen.getByText("Forecast scores are not available yet.")).toBeTruthy();
  });
});
