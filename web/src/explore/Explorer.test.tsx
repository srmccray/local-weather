import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { Station } from "./api";
import Explorer, { eligible } from "./Explorer";

const at = "2026-12-20T00:00:00Z";
const stations: Station[] = [
  {
    station: "KPAE",
    kind: "observations",
    first: at,
    last: at,
    n: 40,
    variables: ["temperature_c", "wind_gust_ms"],
  },
  {
    station: "KNUW",
    kind: "observations",
    first: at,
    last: at,
    n: 30,
    variables: ["temperature_c"],
  },
  {
    station: "C1035",
    kind: "observations",
    first: at,
    last: at,
    n: 900,
    variables: ["temperature_c"],
  },
  {
    station: "K0S9",
    kind: "observations",
    first: at,
    last: at,
    n: 9,
    variables: ["temperature_c"],
  },
  {
    station: "KXYZ",
    kind: "observations",
    first: at,
    last: at,
    n: 9,
    variables: ["temperature_c"],
  },
  { station: "era5", kind: "daily", first: at, last: at, n: 365, variables: ["daily.tmax_c"] },
];

async function show(hash: string, response: unknown = stations, status = 200) {
  window.history.replaceState(null, "", `/${hash}`);
  vi.stubGlobal(
    "fetch",
    vi.fn<typeof fetch>(async (input) => {
      const url = String(input);
      if (url.startsWith("/api/v1/stations")) {
        return new Response(JSON.stringify(response), { status });
      }
      const empty = {
        variable: "x",
        unit: "°C",
        kind: "observations",
        start: at,
        end: at,
        buckets: 1,
        series: [],
      };
      return new Response(JSON.stringify(empty));
    }),
  );
  render(<Explorer />);
  await act(async () => {});
}

afterEach(() => {
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

describe("US-0076 the Data page shell", () => {
  it("offers stations that have the variable, and history sources for daily ones", () => {
    expect(eligible(stations, "wind_gust_ms").map((s) => s.station)).toEqual(["KPAE"]);
    expect(eligible(stations, "daily.tmax_c").map((s) => s.station)).toEqual(["era5"]);
    expect(eligible(stations, "visibility_m")).toEqual([]);
  });

  it("starts on the first station and writes the view to the URL", async () => {
    await show("#/explore");
    expect(screen.getByRole("heading", { name: "Data explorer" })).toBeTruthy();
    expect(screen.getByRole("checkbox", { name: "KPAE" })).toBeChecked();
    expect(window.location.hash).toBe("#/explore?v=temperature_c&s=KPAE&r=7d");
    expect(document.querySelector(".explore-summary")).toHaveTextContent(
      "Temperature for KPAE, over the last 7 d.",
    );
  });

  it("restores a view from the URL and caps stations at four", async () => {
    await show("#/explore?v=temperature_c&s=KPAE,KNUW,C1035,K0S9&r=30d");
    expect(screen.getByRole("button", { name: "30 d" })).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByRole("checkbox", { name: "KXYZ" })).toBeDisabled();
    fireEvent.click(screen.getByRole("checkbox", { name: "KNUW" }));
    expect(window.location.hash).toBe("#/explore?v=temperature_c&s=KPAE,C1035,K0S9&r=30d");
    expect(screen.getByRole("checkbox", { name: "KXYZ" })).not.toBeDisabled();
  });

  it("switches variable, range and dates", async () => {
    await show("#/explore?v=temperature_c&s=KNUW");
    fireEvent.change(screen.getByRole("combobox", { name: "Variable" }), {
      target: { value: "daily.tmax_c" },
    });
    expect(screen.getByRole("group", { name: /Sources/ })).toBeTruthy();
    expect(window.location.hash).toBe("#/explore?v=daily.tmax_c&s=era5&r=7d");
    fireEvent.click(screen.getByRole("button", { name: "All" }));
    expect(window.location.hash).toContain("r=all");
    fireEvent.change(screen.getByLabelText("From"), { target: { value: "1950-01-01" } });
    expect(window.location.hash).toContain("r=all");
    fireEvent.change(screen.getByLabelText("To"), { target: { value: "1950-12-31" } });
    expect(window.location.hash).toBe(
      "#/explore?v=daily.tmax_c&s=era5&from=1950-01-01&to=1950-12-31",
    );
    expect(document.querySelector(".explore-summary")).toHaveTextContent(
      "Daily high for era5, over 1950-01-01 to 1950-12-31.",
    );
  });

  it("says so when stations cannot load, or none has the variable", async () => {
    await show("#/explore", null, 503);
    expect(screen.getByRole("alert")).toHaveTextContent("Stations are unavailable right now.");
    await show("#/explore?v=visibility_m");
    expect(screen.getAllByText("No station has reported this yet.").length).toBeGreaterThan(0);
  });
});
