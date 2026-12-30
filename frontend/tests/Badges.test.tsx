import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { DataTypeBadge, ProviderStatusBadge, SeverityBadge } from "../src/components/Badges";
import { MetricCard } from "../src/components/MetricCard";

describe("RAINCAST UI Badges & Data Separation", () => {
  it("renders distinct badges for all four weather data types", () => {
    render(
      <div>
        <DataTypeBadge type="OBSERVATION" />
        <DataTypeBadge type="FORECAST" />
        <DataTypeBadge type="AI_PREDICTION" />
        <DataTypeBadge type="OFFICIAL_WARNING" />
      </div>
    );
    expect(screen.getByText("OBSERVATION")).toBeInTheDocument();
    expect(screen.getByText("FORECAST")).toBeInTheDocument();
    expect(screen.getByText("AI PREDICTION")).toBeInTheDocument();
    expect(screen.getByText("OFFICIAL WARNING")).toBeInTheDocument();
  });

  it("renders provider status and IMD severity codes", () => {
    render(
      <div>
        <ProviderStatusBadge status="AUTH_REQUIRED" />
        <SeverityBadge severity="ORANGE" />
      </div>
    );
    expect(screen.getByText("AUTH REQUIRED")).toBeInTheDocument();
    expect(screen.getByText("ORANGE")).toBeInTheDocument();
  });

  it("displays Unavailable when metric data is missing instead of inventing a value", () => {
    render(
      <MetricCard
        label="UV Index"
        icon={<span />}
        metric={{
          value: null,
          unit: "UV",
          data_type: "FORECAST",
          source_name: "open_meteo",
          availability: "unavailable",
        }}
      />
    );
    expect(screen.getByText("Unavailable")).toBeInTheDocument();
    expect(screen.getByText("FORECAST")).toBeInTheDocument();
  });
});
