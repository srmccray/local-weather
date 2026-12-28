import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { UnitsProvider } from "../UnitsContext";
import { HistoryHeatmap } from "./HistoryHeatmap";

const era5 = { source: "era5", station: "era5:48.25,-122.50", kind: "modelled" };
const knuw = { source: "nws-observed", station: "KNUW", kind: "observed" };
const gauge = { source: "cocorahs-greenbank", station: "US1WAIS0022", kind: "observed" };

function year() {
  const start = Date.parse("2025-12-25T12:00:00Z");
  return Array.from({ length: 366 }, (_, i) => {
    const date = new Date(start + i * 86_400_000).toISOString().slice(0, 10);
    const last = i === 365;
    return {
      date,
      tmax_c: i === 10 ? null : last ? 10 : 8,
      tmin_c: i === 10 ? null : 2,
      tmean_c: last ? 6 : null,
      precip_mm: i % 3 === 0 ? 7.62 : 0,
      gust_ms: 12,
      hdd: i === 10 ? null : 24,
      cdd: i === 10 ? null : 0,
      normal_tmax_c: 8,
      normal_tmin_c: 2,
      normal_precip_mm: 5,
      anomaly_c: i === 10 ? null : last ? 1 : i % 7 === 0 ? -4 : 0,
      sources: {
        temperature: i === 10 ? null : last ? knuw : era5,
        precip: i % 3 === 0 ? gauge : era5,
      },
    };
  });
}

async function show(coverage?: unknown) {
  vi.stubGlobal(
    "fetch",
    vi.fn<typeof fetch>(
      async () =>
        new Response(
          JSON.stringify({
            schema: 1,
            generated_at: "2026-12-25T21:00:00Z",
            location: { label: "Greenbank, WA", latitude: 48.09, longitude: -122.58 },
            sources: [],
            days: year(),
            coverage,
          }),
          { headers: { "Content-Type": "application/json" } },
        ),
    ),
  );
  const view = render(
    <UnitsProvider>
      <HistoryHeatmap />
    </UnitsProvider>,
  );
  await act(async () => {});
  return view;
}

afterEach(() => {
  vi.unstubAllGlobals();
  localStorage.clear();
});

describe("US-0025 history heatmap", () => {
  it("draws a year of cells, coloured by anomaly, with one tab stop on the newest", async () => {
    const { container } = await show();
    const grid = screen.getByRole("grid", { name: /temperature against normal/ });
    const cells = within(grid).getAllByRole("button");
    expect(cells).toHaveLength(366);
    expect(cells.filter((c) => c.tabIndex === 0)).toHaveLength(1);
    const newest = screen.getByRole("button", { name: "Fri, Dec 25: high 50°F, low 36°F" });
    expect(newest.tabIndex).toBe(0);
    expect(newest.dataset.bin).toBe("1");
    expect(container.querySelector('[data-index="7"]')?.getAttribute("data-bin")).toBe("-2");
    expect(container.querySelector('[data-index="10"]')?.getAttribute("data-bin")).toBe("none");
    expect(within(grid).getAllByRole("row")).toHaveLength(7);
  });

  it("switches to rain", async () => {
    const { container } = await show();
    fireEvent.click(screen.getByRole("button", { name: "Rain" }));
    expect(screen.getByRole("grid", { name: /rain, the last year/ })).toBeInTheDocument();
    expect(container.querySelector('[data-index="0"]')?.getAttribute("data-bin")).toBe("2");
    expect(container.querySelector('[data-index="1"]')?.getAttribute("data-bin")).toBe("0");
    expect(screen.getByRole("button", { name: "Thu, Dec 25: 0.30 in rain" })).toBeInTheDocument();
  });

  it("moves by keyboard: a day up or down, a week left or right", async () => {
    const { container } = await show();
    const newest = container.querySelector<HTMLButtonElement>('[data-index="365"]')!;
    newest.focus();
    fireEvent.keyDown(newest, { key: "ArrowLeft" });
    expect(document.activeElement).toBe(container.querySelector('[data-index="358"]'));
    fireEvent.keyDown(document.activeElement!, { key: "ArrowUp" });
    expect(document.activeElement).toBe(container.querySelector('[data-index="357"]'));
    fireEvent.keyDown(document.activeElement!, { key: "Home" });
    expect(document.activeElement).toBe(container.querySelector('[data-index="0"]'));
    expect((document.activeElement as HTMLButtonElement).tabIndex).toBe(0);
  });

  it("opens the day's drawer with values, the normal and sources", async () => {
    const { container } = await show();
    fireEvent.click(container.querySelector('[data-index="365"]')!);
    const drawer = screen.getByRole("dialog", { name: "Fri, Dec 25" });
    expect(drawer).toHaveTextContent("High50°F");
    expect(drawer).toHaveTextContent("Low36°F");
    expect(drawer).toHaveTextContent("Rain0.00 in");
    expect(drawer).toHaveTextContent("Gust27 mph");
    expect(drawer).toHaveTextContent("Normal46°F / 36°F");
    expect(drawer).toHaveTextContent("24 heating, 0 cooling");
    expect(drawer).toHaveTextContent("Temperature: observed at KNUW. Rain: ERA5 (modelled).");
  });

  it("captions the record's coverage, warning once a hollow day is overdue (TASK-0051)", async () => {
    const pending = await show({
      missing: ["2026-12-20", "2026-12-21", "2026-12-22", "2026-12-23", "2026-12-24"],
      overdue: [],
      era5_through: "2026-12-18",
    });
    const quiet = pending.container.querySelector(".history-coverage");
    expect(quiet?.textContent).toBe("ERA5 through Dec 18; 5 recent days pending");
    expect(quiet?.hasAttribute("data-warn")).toBe(false);
    pending.unmount();
    const stalled = await show({
      missing: ["2026-12-10", "2026-12-11", "2026-12-12", "2026-12-23"],
      overdue: ["2026-12-10", "2026-12-11", "2026-12-12"],
      era5_through: "2026-12-09",
    });
    const warn = stalled.container.querySelector(".history-coverage");
    expect(warn?.textContent).toBe("3 days missing");
    expect(warn?.hasAttribute("data-warn")).toBe(true);
  });

  it("shows no coverage caption when the read model has none", async () => {
    const { container } = await show();
    expect(container.querySelector(".history-coverage")).toBeNull();
  });
});
