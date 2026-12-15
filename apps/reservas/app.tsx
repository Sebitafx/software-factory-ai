import { useEffect, useState, type FormEvent } from "react";
import { createRoot } from "react-dom/client";
import { format, slots, type Entry } from "./stats";
import "./style.css";

function Agenda() {
  const nextDay = new Intl.DateTimeFormat("sv-SE", {
    timeZone: "America/Lima",
  }).format(new Date(Date.now() + 86400000));
  const [day, setDay] = useState(nextDay),
    [room, select] = useState("Cedro"),
    [rows, show] = useState<Entry[]>([]);
  const [busy, wait] = useState(false),
    [error, warn] = useState(""),
    [version, refresh] = useState(0);
  useEffect(() => {
    let active = true;
    if (!day) {
      show([]);
      return;
    }
    wait(true);
    fetch("/api/bookings?day=" + day)
      .then(async (r) => {
        if (!r.ok) throw Error();
        const list = await r.json();
        if (active) show(list);
      })
      .catch(() => {
        if (active) warn("No se pudo consultar la agenda.");
      })
      .finally(() => {
        if (active) wait(false);
      });
    return () => {
      active = false;
    };
  }, [day, version]);
  const available = slots(rows, room);
  async function update(id?: number, form?: HTMLFormElement) {
    const data = form ? new FormData(form) : null;
    wait(true);
    warn("");
    try {
      const r = await fetch("/api/bookings" + (id ? "/" + id : ""), {
        method: id ? "DELETE" : "POST",
        headers: { "Content-Type": "application/json" },
        body: data
          ? JSON.stringify({
              room,
              day,
              hour: Number(data.get("hour")),
              alias: data.get("alias"),
            })
          : undefined,
      });
      if (!r.ok) {
        const msg = (await r.json()).detail;
        warn(typeof msg === "string" ? msg : "Revisa el turno y tu alias.");
      } else form?.reset();
    } catch {
      warn("No se pudo actualizar la reserva.");
    } finally {
      refresh((n) => n + 1);
    }
  }
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    update(undefined, e.currentTarget);
  }
  return (
    <main className="max-w-5xl mx-auto px-5 pb-14">
      <header className="flex justify-between items-center py-7 border-b border-stone-300">
        <strong className="flex items-center gap-2">
          <span className="logo">T</span>Turno
        </strong>
        <small>Biblioteca · Lima</small>
      </header>
      <div className="flex flex-wrap items-end justify-between gap-4 my-10">
        <div>
          <p className="text-xs uppercase tracking-widest font-bold text-indigo-800">
            Agenda de estudio
          </p>
          <h1 className="text-4xl sm:text-5xl tracking-tight mt-3">
            Reserva una sala
          </h1>
        </div>
        <label>
          Fecha
          <input
            aria-label="Fecha"
            type="date"
            value={day}
            disabled={busy}
            onChange={(e) => {
              setDay(e.target.value);
              warn("");
            }}
          />
        </label>
      </div>
      <div className="grid md:grid-cols-[320px_1fr] gap-6 items-start">
        <form onSubmit={submit} className="card grid gap-5">
          <h2>Nuevo turno</h2>
          <label>
            Sala
            <select
              aria-label="Sala"
              value={room}
              onChange={(e) => select(e.target.value)}
            >
              {["Cedro", "Olivo", "Pino"].map((name) => (
                <option key={name}>{name}</option>
              ))}
            </select>
          </label>
          <label>
            Horario
            <select aria-label="Horario" name="hour" required>
              {available.map((h) => (
                <option key={h} value={h}>
                  {format(h)} – {format(h + 1)}
                </option>
              ))}
            </select>
          </label>
          <label>
            Alias
            <input
              name="alias"
              required
              maxLength={36}
              placeholder="Ej. Colibrí"
            />
          </label>
          {error && (
            <div role="alert" className="text-red-700">
              {error}
            </div>
          )}
          <button disabled={!day || busy || !available.length}>
            Reservar sala
          </button>
          <small>Usa un alias ficticio. La agenda es pública.</small>
        </form>
        <section className="card">
          <div className="flex justify-between items-center mb-6">
            <h2>Reservas del día</h2>
            <span className="px-3 py-1 rounded-full bg-indigo-100">
              {rows.length}
            </span>
          </div>
          {!rows.length && (
            <p className="py-14 text-center text-slate-500">
              {busy ? "Cargando…" : "Todavía no hay reservas."}
            </p>
          )}
          {rows.map((r) => (
            <article
              key={r.id}
              className="border-t border-stone-200 py-5 flex gap-4 items-center flex-wrap"
            >
              <strong className="text-xl">{format(r.hour)}</strong>
              <div className="flex-1 min-w-24 break-all">
                <b>{r.room}</b>
                <small className="block">{r.alias}</small>
              </div>
              <button disabled={busy} onClick={() => update(r.id)}>
                Cancelar
              </button>
            </article>
          ))}
        </section>
      </div>
    </main>
  );
}
createRoot(document.getElementById("root")!).render(<Agenda />);
