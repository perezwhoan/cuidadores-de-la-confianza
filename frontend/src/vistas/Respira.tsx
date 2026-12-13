// «Respira»: primer auxilio emocional del propio servidor. Voluntario, no diagnostica, no reemplaza a un profesional.
// Solo se cuenta el uso agregado por entidad y mes (sin persona).
import { useEffect, useRef, useState } from "react";
import { contarUso, getRespira, getRespiraAgregado, type Ejercicio, type Origen, type Recurso, type RespiraAgregado, type RespiraData } from "../api_bienestar";
import { Cargando, Falla, Volver } from "../componentes";
import "../estilos_bienestar.css";

const TEXTO_FASE = { inhala: "Toma aire", sosten: "Sostén", exhala: "Suelta el aire" } as const;
const DURACIONES = [60, 120, 180];

function usaMenosMovimiento() {
  return typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
}
const mmss = (s: number) => `${Math.floor(s / 60)}:${String(Math.max(0, Math.floor(s % 60))).padStart(2, "0")}`;

/** Botón de entrada a Respira (desde el inicio y desde la ayuda en caliente). */
export function AccesoRespira({ ir, origen = "inicio" }: { ir: (r: string) => void; origen?: Origen }) {
  return (
    <button className={`respira-acceso ${origen}`} onClick={() => ir(`respira/${origen}`)}>
      <span className="respira-punto" aria-hidden="true" />
      <span className="respira-acceso-txt">
        <b>{origen === "ayuda" ? "¿Te sobrepasó? Primero, respira" : "¿Turno pesado? Respira un minuto"}</b>
        <span>{origen === "ayuda" ? "Un minuto para ti antes de seguir. Nadie ve que entraste." : "Para ti, sin salir de tu puesto. Nadie ve que entraste."}</span>
      </span>
      <span aria-hidden="true" className="respira-flecha">→</span>
    </button>
  );
}

function Respiracion({ ejercicios, alEmpezar }: { ejercicios: Ejercicio[]; alEmpezar: () => void }) {
  const [idx, setIdx] = useState(0);
  const [dur, setDur] = useState(60);
  const [estado, setEstado] = useState<"listo" | "corriendo" | "pausa" | "fin">("listo");
  const [ms, setMs] = useState(0);
  const [vibrar, setVibrar] = useState(false);
  const base = useRef(0);
  const faseAnterior = useRef(-1);
  const quieto = usaMenosMovimiento();
  const ej = ejercicios[idx];
  const ciclo = ej.fases.reduce((s, f) => s + f.seg, 0);

  useEffect(() => {
    if (estado !== "corriendo") return;
    base.current = performance.now() - ms;
    const t = window.setInterval(() => {
      const ahora = performance.now() - base.current;
      if (ahora >= dur * 1000) { setMs(dur * 1000); setEstado("fin"); return; }
      setMs(ahora);
    }, 100);
    return () => window.clearInterval(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [estado, dur]);

  // fase actual dentro del ciclo
  const seg = ms / 1000;
  let enCiclo = seg % ciclo, i = 0;
  while (i < ej.fases.length - 1 && enCiclo >= ej.fases[i].seg) { enCiclo -= ej.fases[i].seg; i++; }
  const fase = ej.fases[i];
  const quedaFase = Math.ceil(fase.seg - enCiclo);
  const activo = estado === "corriendo" || estado === "pausa";
  const nFase = Math.floor(seg / ciclo) * ej.fases.length + i;

  useEffect(() => {
    if (estado === "corriendo" && nFase !== faseAnterior.current) {
      if (vibrar && "vibrate" in navigator) navigator.vibrate(fase.fase === "sosten" ? 30 : 60);
      faseAnterior.current = nFase;
    }
  }, [nFase, estado, vibrar, fase.fase]);

  // tamaño del círculo: crece al tomar aire, baja al soltarlo, se queda quieto al sostener
  const anterior = ej.fases[(i - 1 + ej.fases.length) % ej.fases.length];
  const p = enCiclo / fase.seg;
  const ahora = fase.fase === "inhala" ? 0.7 + 0.3 * p : fase.fase === "exhala" ? 1 - 0.3 * p : anterior.fase === "inhala" ? 1 : 0.7;
  const objetivo = !activo ? 0.7 : estado === "pausa" ? ahora : fase.fase === "inhala" ? 1 : fase.fase === "exhala" ? 0.7 : ahora;
  const estilo = quieto ? undefined : { transform: `scale(${objetivo})`, transitionDuration: estado === "corriendo" ? `${fase.seg - enCiclo}s` : estado === "pausa" ? "0s" : "0.4s" };

  const empezar = () => { if (estado === "listo" || estado === "fin") { setMs(0); faseAnterior.current = -1; alEmpezar(); } setEstado("corriendo"); };
  const reiniciar = () => { setEstado("listo"); setMs(0); };

  return (
    <div className="tarjeta respira-caja">
      <div className="respira-opciones" role="group" aria-label="Ejercicio">
        {ejercicios.map((e, k) => (
          <button key={e.codigo} className={`respira-chip ${k === idx ? "activo" : ""}`} aria-pressed={k === idx}
            disabled={activo} onClick={() => { setIdx(k); reiniciar(); }}>{e.nombre}</button>
        ))}
      </div>
      <p className="respira-detalle">{ej.detalle}</p>

      <div className="respira-escena" aria-live="polite">
        <div className={`respira-halo ${activo ? fase.fase : ""}`} style={estilo} />
        <div className={`respira-circulo ${activo ? fase.fase : ""}`} style={estilo} />
        <div className="respira-texto">
          {estado === "fin" ? <><b>Bien hecho</b><span>Vuelve cuando lo necesites</span></>
            : activo ? <><b>{TEXTO_FASE[fase.fase]}</b><span className="respira-cuenta">{quedaFase}</span></>
              : <><b>Cuando quieras</b><span>Siéntate cómodo y afloja los hombros</span></>}
        </div>
      </div>

      {activo && (
        <div className="respira-pasos" aria-hidden="true">
          {ej.fases.map((f, k) => <span key={k} className={k === i ? "activo" : ""}>{TEXTO_FASE[f.fase]} {f.seg}</span>)}
        </div>
      )}

      <div className="respira-tiempo">
        {activo || estado === "fin"
          ? <span><b>{mmss(dur - seg)}</b> de {mmss(dur)}</span>
          : <div className="respira-opciones" role="group" aria-label="Duración">
              {DURACIONES.map((d) => <button key={d} className={`respira-chip chico ${d === dur ? "activo" : ""}`} aria-pressed={d === dur} onClick={() => setDur(d)}>{d / 60} min</button>)}
            </div>}
      </div>
      <div className="respira-barra"><span style={{ width: `${Math.min(100, (seg / dur) * 100)}%` }} /></div>

      <div className="grilla" style={{ marginTop: 14 }}>
        {estado === "corriendo"
          ? <button className="btn amarillo" onClick={() => setEstado("pausa")}>Pausar</button>
          : <button className="btn amarillo" onClick={empezar}>{estado === "pausa" ? "Seguir" : estado === "fin" ? "Otra vez" : "Empezar"}</button>}
        <button className="btn claro" disabled={estado === "listo"} onClick={reiniciar}>{estado === "fin" ? "Listo" : "Terminar"}</button>
      </div>
      {"vibrate" in navigator && (
        <label className="respira-vibrar"><input type="checkbox" checked={vibrar} onChange={(e) => setVibrar(e.target.checked)} /> Vibrar en cada cambio, para hacerlo con los ojos cerrados</label>
      )}
    </div>
  );
}

export function Respira({ ir, origen }: { ir: (r: string) => void; origen?: string }) {
  const [d, setD] = useState<RespiraData | null>(null);
  const [error, setError] = useState("");
  const contados = useRef(new Set<Recurso>());
  const org: Origen = origen === "ayuda" || origen === "inicio" ? origen : "directo";
  useEffect(() => { getRespira().then(setD).catch((e) => setError(e.message)); }, []);
  // se cuenta una vez por visita y por recurso; no se guarda quién
  const contar = (r: Recurso) => { if (!contados.current.has(r)) { contados.current.add(r); contarUso(r, org); } };

  if (error) return <Falla msg={error} />;
  if (!d) return <Cargando />;
  return (
    <>
      <Volver onClick={() => ir(org === "ayuda" ? "ayuda" : "inicio")} />
      <p className="titulo-grande">Respira</p>
      <p className="sub">Atender a una persona alterada también te alcanza a ti. Esto es para el momento en que te sientes sobrepasado.</p>
      <p className="respira-privado"><span aria-hidden="true">🔒</span> {d.privacidad}</p>

      <Respiracion ejercicios={d.ejercicios} alEmpezar={() => contar("respiracion")} />

      <div className="tarjeta">
        <h3>Si no tienes ni un minuto</h3>
        {d.tecnicas.map((t) => (
          <details key={t.codigo} className="respira-tecnica" onToggle={(e) => { if ((e.target as HTMLDetailsElement).open) contar("tecnica_rapida"); }}>
            <summary>{t.titulo}</summary>
            <p>{t.como}</p>
          </details>
        ))}
      </div>

      <div className="tarjeta">
        <h3>Si necesitas hablar con alguien</h3>
        <p className="sub" style={{ marginTop: 0 }}>Pedir ayuda es parte de cuidarte. Sirve igual si eres de planta o contratista.</p>
        {d.rutas.map((r) => (
          <div key={r.codigo} className={`respira-ruta ${r.verificado ? "" : "pendiente"}`}>
            <div>
              <b>{r.nombre}</b>
              <p>{r.detalle}</p>
              <span className="respira-fuente">{r.verificado ? `Fuente: ${r.fuente}` : `Por completar · ${r.fuente}`}</span>
            </div>
            {r.telefono && <a className={`btn chico ${r.codigo === "123" ? "negro" : ""}`} href={`tel:${r.telefono}`} onClick={() => contar("rutas")}>Llamar al {r.telefono}</a>}
          </div>
        ))}
      </div>

      <div className="tarjeta amarilla respira-aviso">
        <b>Esto no es una consulta.</b> {d.aviso.replace(/^Esto es autocuidado, no una consulta\.\s*/, "")}
      </div>

      <button className="acceso" style={{ width: "100%" }} onClick={() => ir("reporte")}>
        <b>Después del caso difícil, cuéntalo</b>
        <span>En «Me pasó esto», sin nombres: así tu equipo sabe qué entrenar.</span>
      </button>
    </>
  );
}

const MES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
const NOMBRE_RECURSO: Record<Recurso, string> = { respiracion: "Respiración guiada", tecnica_rapida: "Técnicas rápidas", rutas: "Llamadas a una línea de ayuda" };
const cifra = (v: number | null) => (v == null ? "menos de 5" : String(v));

/** Tarjeta para el panel del enlace (su entidad) y de la Secretaría (todas): solo agregados. */
export function RespiraPanel({ entidad }: { entidad: string | null }) {
  const [d, setD] = useState<RespiraAgregado | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { getRespiraAgregado(entidad).then(setD).catch((e) => setError(e.message)); }, [entidad]);
  if (error) return null;   // si no hay acceso, la tarjeta simplemente no aparece
  if (!d) return null;
  const max = Math.max(1, ...d.por_mes.map((m) => m.veces ?? 0));
  return (
    <div className="tarjeta respira-panel">
      <div className="fila entre" style={{ flexWrap: "wrap" }}>
        <h3>Respira · bienestar del equipo</h3>
        <span className="etiqueta clara">Solo agregados</span>
      </div>
      <p className="sub" style={{ marginTop: 0 }}>Cuántas veces se usó el primer auxilio emocional{entidad ? "" : " en el Distrito"}. {d.nota}</p>
      <div className="respira-panel-cols">
        <div>
          <p style={{ margin: "8px 0 4px" }}><span className="cifra verde">{cifra(d.total)}</span> <span className="sub">usos en total</span></p>
          <p className="sub" style={{ fontSize: 13 }}>Llegaron desde la ayuda en caliente: <b>{cifra(d.desde_ayuda_en_caliente)}</b></p>
          {(Object.keys(NOMBRE_RECURSO) as Recurso[]).map((r) => (
            <div key={r} className="fila entre respira-panel-fila"><span>{NOMBRE_RECURSO[r]}</span><b>{cifra(d.por_recurso[r])}</b></div>
          ))}
        </div>
        <div className="respira-meses" role="img" aria-label={`Usos por mes: ${d.por_mes.map((m) => `${m.periodo} ${cifra(m.veces)}`).join(", ")}`}>
          {d.por_mes.map((m) => (
            <div key={m.periodo} className="respira-mes">
              <span className="respira-mes-v">{m.veces ?? "<5"}</span>
              <span className={`respira-mes-barra ${m.veces == null ? "oculta" : ""}`} style={{ height: `${m.veces == null ? 18 : Math.max(8, (m.veces / max) * 100)}%` }} />
              <span className="respira-mes-n">{MES[Number(m.periodo.slice(5, 7)) - 1]}</span>
            </div>
          ))}
        </div>
      </div>
      {d.por_entidad && (
        <div style={{ marginTop: 10 }}>
          {d.por_entidad.map((e) => <div key={e.id} className="fila entre respira-panel-fila"><span>{e.nombre}</span><b>{cifra(e.veces)}</b></div>)}
        </div>
      )}
      <div className="aviso" style={{ marginTop: 10 }}><b>Para el plan de SST:</b> {d.para_sst} Incluye datos de ejemplo.</div>
    </div>
  );
}
