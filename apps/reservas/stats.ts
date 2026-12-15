export type Entry = { id: number; alias: string; room: string; hour: number };
export const slots = (rows: Entry[], room: string) =>
  Array.from({ length: 11 }, (_, i) => 8 + i).filter(
    (h) => !rows.some((x) => x.hour === h && x.room === room),
  );
export const format = (h: number) => String(h).padStart(2, "0") + ":00";
