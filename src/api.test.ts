import { afterEach, expect, it, vi } from "vitest";

import { deleteAdminSession } from "./api";


afterEach(() => vi.unstubAllGlobals());


it("accepts the empty success response when an admin deletes a session", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, status: 204, json: vi.fn().mockRejectedValue(new Error("no body")) }));

  await expect(deleteAdminSession("token", 7)).resolves.toBeUndefined();
});
