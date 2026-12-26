import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { WeatherIconName } from "../api/readModels";
import { WeatherIcon } from "./WeatherIcon";

const NAMES: WeatherIconName[] = [
  "clear",
  "partly",
  "cloudy",
  "drizzle",
  "rain",
  "heavy-rain",
  "showers",
  "sleet",
  "snow",
  "fog",
  "wind",
  "thunder",
];

describe("WeatherIcon (TASK-0067)", () => {
  it.each(NAMES)("%s draws in day and night, decorative unless labelled", (name) => {
    for (const night of [false, true]) {
      const { container, unmount } = render(<WeatherIcon name={name} night={night} />);
      const svg = container.querySelector("svg")!;
      expect(svg.querySelectorAll("path, circle").length).toBeGreaterThan(0);
      expect(svg).toHaveAttribute("aria-hidden", "true");
      unmount();
    }
    const { getByRole } = render(<WeatherIcon name={name} label="Rain" />);
    expect(getByRole("img", { name: "Rain" })).toBeInTheDocument();
  });

  it("clear and partly switch the sun for the moon at night", () => {
    for (const name of ["clear", "partly", "showers"] as const) {
      const day = render(<WeatherIcon name={name} />).container;
      const night = render(<WeatherIcon name={name} night />).container;
      expect(day.querySelector(".icon-sun")).not.toBeNull();
      expect(night.querySelector(".icon-moon")).not.toBeNull();
      expect(night.querySelector(".icon-sun")).toBeNull();
    }
  });
});
