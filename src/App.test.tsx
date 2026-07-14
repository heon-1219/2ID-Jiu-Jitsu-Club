import { fireEvent, render, screen } from "@solidjs/testing-library";
import { afterEach, describe, expect, it, vi } from "vitest";

import { App } from "./App";


const sessions = [
  {
    id: 1,
    title: "Beginner Jiu Jitsu",
    starts_at: "2026-07-20T19:00:00+09:00",
    ends_at: "2026-07-20T20:30:00+09:00",
    notes: "Bring water.",
    capacity: 20,
    signup_count: 4,
    spots_left: 16
  },
  {
    id: 2,
    title: "Open Mat",
    starts_at: "2026-07-22T19:00:00+09:00",
    ends_at: "2026-07-22T20:30:00+09:00",
    notes: "All levels welcome.",
    capacity: 20,
    signup_count: 20,
    spots_left: 0
  }
];


afterEach(() => vi.unstubAllGlobals());


function renderApp() {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, json: async () => sessions }));
  return render(() => <App />);
}


describe("public club page", () => {
  it("prioritizes the schedule before club details and does not render the 2ID top-left mark", async () => {
    const { container } = renderApp();

    const schedule = await screen.findByRole("heading", { name: "Training schedule" });
    const location = screen.getByText(/2nd floor Sittman Gym/i);

    expect(schedule.compareDocumentPosition(location) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(container.querySelector(".club-mark")).toBeNull();
  });

  it("shows the gym location and switches the visible copy to Korean", async () => {
    renderApp();

    expect(await screen.findByText(/2nd floor Sittman Gym/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "한국어" }));

    expect(screen.getAllByText(/USAG 험프리스/).length).toBeGreaterThan(0);
    expect(screen.getByText(/2층 시트먼 체육관/)).toBeInTheDocument();
  });

  it("validates public sign-up details and shows a full session as unavailable", async () => {
    renderApp();

    await screen.findByText("Beginner Jiu Jitsu");
    expect(screen.getByRole("button", { name: "Full" })).toBeDisabled();
    fireEvent.click(screen.getByRole("button", { name: "Sign up" }));
    fireEvent.click(screen.getByRole("button", { name: "Reserve spot" }));

    expect(screen.getByText("Enter your name and phone number.")).toBeInTheDocument();
  });
});
