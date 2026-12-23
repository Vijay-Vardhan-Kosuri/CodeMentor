import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { StatusBadge } from "../components/StatusBadge";

describe("StatusBadge", () => {
  it("formats underscored status values cleanly", () => {
    render(<StatusBadge value="changes_requested" />);
    expect(screen.getByText("changes requested")).toBeInTheDocument();
  });
});
