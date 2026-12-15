import { it, expect } from "vitest";
import { slots, format } from "./stats";
it("omite solo el turno de la sala ocupada", () => {
  const rows = [{ id: 1, alias: "Sol", room: "Cedro", hour: 9 }];
  expect(slots(rows, "Cedro")).not.toContain(9);
  expect(slots(rows, "Pino")).toHaveLength(11);
  expect(format(9)).toBe("09:00");
});
