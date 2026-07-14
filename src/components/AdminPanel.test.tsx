import { fireEvent, render, screen } from "@solidjs/testing-library";
import { afterEach, describe, expect, it, vi } from "vitest";

import { AdminPanel } from "./AdminPanel";


afterEach(() => vi.unstubAllGlobals());


describe("admin panel", () => {
  it("keeps private attendance data hidden until the administrator signs in", async () => {
    vi.stubGlobal("fetch", vi.fn((path: string) => {
      if (path === "/api/admin/login") return Promise.resolve({ ok: true, json: async () => ({ access_token: "test-token" }) });
      if (path === "/api/admin/sessions") return Promise.resolve({ ok: true, json: async () => [] });
      if (path === "/api/admin/stats") return Promise.resolve({ ok: true, json: async () => ({ members: [], hours: { week: 0, month: 0, quarter: 0, year: 0, all_time: 0 } }) });
      return Promise.resolve({ ok: false, json: async () => ({ detail: "Unexpected route" }) });
    }));
    render(() => <AdminPanel language="en" onClose={() => undefined} />);

    expect(screen.getByText("Admin sign in")).toBeInTheDocument();
    expect(screen.queryByText("Member attendance")).not.toBeInTheDocument();
    fireEvent.input(screen.getByLabelText("Admin ID"), { target: { value: "2idsbdeumt" } });
    fireEvent.input(screen.getByLabelText("Password"), { target: { value: "1q2w3e4r!!" } });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByText("Member attendance")).toBeInTheDocument();
    expect(screen.getByText("Session admin")).toBeInTheDocument();
  });
});
