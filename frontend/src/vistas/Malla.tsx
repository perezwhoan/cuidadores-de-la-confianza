// Malla: la malla curricular dibujada como un mapa de transporte (malla curricular y malla vial).
// Cada troncal es un enfoque, cada estación un tema y cada portal una sesión en vivo o presencial.
// El nombre visible es el tema: `corto` en el mapa y `tema` completo en la lista y el detalle.
// Las estaciones hechas quedan rellenas: así se ven los huecos («mi malla está toda sombreada»).
import { useEffect, useRef, useState } from "react";
import { NOMBRE_HAB } from "../api";
import { mallaApi, type Estacion, type EstadoEstacion, type MallaDatos, type Troncal } from "../api_malla";
import { Cargando, Falla, Volver } from "../componentes";
import "../estilos_malla.css";

type Ir = (r: string) => void;
export const RUTA_MALLA = "malla";

const ESTADO: Record<EstadoEstacion, string> = { hecha: "Hecha", en_curso: "En curso", por_hacer: "Por hacer" };
const MODALIDAD = { en_vivo: "Sesión en vivo", presencial: "Sesión presencial" };

// Texto legible sobre fondo claro para colores muy claros (el amarillo de lo socioemocional).
function tinta(hex: string) {
  const n = parseInt(hex.slice(1), 16);
  const lum = (0.299 * (n >> 16) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255)) / 255;
  return lum > 0.6 ? "#8A5A00" : hex;
}

// ------------------------------------------------------------ geometría del mapa (esquema, no geografía)
const W = 1310, H = 790;
const HX = 70;            // el intercambio central
const X0 = 232, GAP = 60; // primera estación de cada troncal y distancia entre estaciones
const Y0 = 135, FILA = 140; // las etiquetas (temas cortos, inclinadas) caben entre una troncal y la de arriba
const ORDEN = ["SUB", "C80", "C26", "AME", "CAR"];   // orden de las filas, de arriba abajo (por id; la base va al centro)

// El nombre del intercambio va en dos líneas, encima, donde no pasan las troncales.
function partir(s: string) {
  const i = s.indexOf(" ", Math.floor(s.length / 2) - 3);
  return i > 0 ? [s.slice(0, i), s.slice(i + 1)] : [s];
}

interface Punto { t: Troncal; e: Estacion; x: number; y: number; hub: boolean }

function geometria(troncales: Troncal[]) {
  const orden = [...troncales].sort((a, b) => {
    const ia = ORDEN.indexOf(a.id), ib = ORDEN.indexOf(b.id);
    return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib);
  });
  const hubT = orden.find((t) => t.id === "C26") ?? orden[0];
  const yHub = Y0 + orden.indexOf(hubT) * FILA;
  const puntos: Punto[] = [];
  const lineas = orden.map((t, fila) => {
    const y = Y0 + fila * FILA;
    const esHub = t === hubT;
    t.estaciones.forEach((e, i) => {
      if (esHub && i === 0) puntos.push({ t, e, x: HX, y: yHub, hub: true });
      else puntos.push({ t, e, x: X0 + (esHub ? i - 1 : i) * GAP, y, hub: false });
    });
    const ultimo = X0 + (t.estaciones.length - (esHub ? 2 : 1)) * GAP;
    const d = esHub ? `M ${HX} ${yHub} L ${ultimo} ${y}`
      : `M ${HX} ${yHub} C ${HX + 95} ${yHub}, ${X0 - 110} ${y}, ${X0 - 30} ${y} L ${ultimo} ${y}`;
    return { t, y, d, ultimo };
  });
  return { puntos, lineas };
}

// ------------------------------------------------------------ la vista
export function Malla({ ir }: { ir: Ir }) {
  const [m, setM] = useState<MallaDatos | null>(null);
  const [error, setError] = useState("");
  const [sel, setSel] = useState<string | null>(null);
  const [abierta, setAbierta] = useState<string | null>(null);
  const detalle = useRef<HTMLDivElement>(null);

  useEffect(() => { mallaApi.mia().then(setM).catch((e) => setError(e.message)); }, []);

  const [vuelta, setVuelta] = useState(0);
  const elegir = (id: string) => { setSel(id); setVuelta((n) => n + 1); };
  // al elegir una estación (en el mapa, en la lista o en «Tu próxima parada»), se va a su detalle
  useEffect(() => { if (vuelta) detalle.current?.scrollIntoView({ behavior: "smooth", block: "start" }); }, [vuelta]);

  if (error) return <Falla msg={error} />;
  if (!m) return <Cargando texto="Cargando tu malla…" />;

  const todas = m.troncales.flatMap((t) => t.estaciones.map((e) => ({ t, e })));
  const elegida = todas.find((x) => x.e.id === sel);
  const tAbierta = m.troncales.find((t) => t.id === abierta);

  return (
    <div className="malla-ancho">
      <Volver onClick={() => ir("inicio")} />
      <h1 className="titulo-grande">Malla</h1>
      <p className="sub malla-intro">Tu mapa de estudios, dibujado como un mapa de transporte. Cada <b>troncal</b> es un enfoque, cada <b>estación</b> un tema y cada <b>portal</b> una sesión en vivo o presencial. Lo que ya hiciste queda relleno.</p>

      {m.proxima ? (
        <div className="tarjeta amarilla malla-proxima">
          <div className="malla-proxima-txt">
            <span className="etiqueta">Tu próxima parada</span>
            <h2>{m.proxima.tema}</h2>
            <p>Troncal <b>{m.proxima.troncal}</b>. {m.proxima.motivo}</p>
          </div>
          <button className="btn negro" onClick={() => elegir(m.proxima!.estacion_id)}>Ver la estación</button>
        </div>
      ) : (
        <div className="tarjeta amarilla"><h2>¡Tu malla está toda sombreada!</h2><p>Hiciste todas las estaciones y portales.</p></div>
      )}

      <div className="malla-resumen">
        <span><b>{m.resumen.hechas} de {m.resumen.total}</b> estaciones hechas ({m.resumen.pct} %)
          {m.resumen.en_curso > 0 && <> · {m.resumen.en_curso} en curso</>}</span>
        <Leyenda />
      </div>

      <div className="malla-mapa" role="region" aria-label="Mapa de la malla. Desplázate para verlo completo.">
        <Mapa m={m} sel={sel} onElegir={elegir} />
      </div>
      <p className="malla-pista">Desliza el mapa hacia los lados para verlo completo, o abre una troncal más abajo.</p>

      <div ref={detalle} className="malla-ancla">
        {elegida && <Detalle t={elegida.t} e={elegida.e} m={m} ir={ir} onCerrar={() => setSel(null)} />}
      </div>

      <h2 className="malla-h2">Avance por troncal</h2>
      <div className="malla-troncales">
        {m.troncales.map((t) => (
          <button key={t.id} className={`malla-tarjeta ${abierta === t.id ? "activa" : ""}`} style={{ borderTopColor: t.color }}
                  onClick={() => setAbierta(abierta === t.id ? null : t.id)} aria-expanded={abierta === t.id}>
            <span className="malla-tnombre" style={{ color: tinta(t.color) }}>{t.troncal}</span>
            <span className="malla-tenfoque">{t.enfoque}</span>
            <span className="malla-barra"><span style={{ width: `${t.avance.pct}%`, background: t.color }} /></span>
            <span className="malla-tcifra">{t.avance.hechas} de {t.avance.total} · {t.avance.pct} %</span>
            <span className="malla-tver">{abierta === t.id ? "Cerrar" : "Ver estaciones"}</span>
          </button>
        ))}
      </div>
      {tAbierta && <Ruta t={tAbierta} sel={sel} proxima={m.proxima?.estacion_id} onElegir={elegir} />}

      <div className="tarjeta malla-nota">
        <p><b>Cómo se calcula:</b> {m.como_se_calcula}</p>
        <p className="sub">Fuentes: {m.fuentes.join(" · ")}. Ciclos del Plan Anual 2026: {Object.values(m.ciclos).join(", ")}.</p>
      </div>
    </div>
  );
}

// ------------------------------------------------------------ el mapa en SVG
function Mapa({ m, sel, onElegir }: { m: MallaDatos; sel: string | null; onElegir: (id: string) => void }) {
  const { puntos, lineas } = geometria(m.troncales);
  const proxima = m.proxima?.estacion_id;
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="malla-svg" role="img" aria-label="Mapa de troncales de la malla">
      {lineas.map(({ t, d }) => <path key={t.id} d={d} fill="none" stroke={t.color} strokeWidth={9} strokeLinecap="round" strokeLinejoin="round" />)}
      {lineas.map(({ t, y, ultimo }) => (
        <g key={`n-${t.id}`}>
          <text x={ultimo + 30} y={y + 5} className="malla-svg-troncal" fill={tinta(t.color)}>{t.troncal}</text>
          <text x={ultimo + 30} y={y + 22} className="malla-svg-enfoque">{t.enfoque}</text>
        </g>
      ))}
      {puntos.map(({ t, e, x, y, hub }) => {
        const activa = sel === e.id;
        const lbl = `${e.tema}. ${ESTADO[e.estado]}.`;
        return (
          <g key={e.id} className="malla-est" role="button" tabIndex={0} aria-label={lbl} aria-pressed={activa}
             onClick={() => onElegir(e.id)} onKeyDown={(ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); onElegir(e.id); } }}>
            <title>{lbl}</title>
            <circle cx={x} cy={y} r={22} fill="transparent" />
            {proxima === e.id && <circle cx={x} cy={y} r={19} className="malla-pulso" />}
            {activa && <circle cx={x} cy={y} r={hub ? 22 : 17} fill="none" stroke="#202729" strokeWidth={3} />}
            <Marca x={x} y={y} color={t.color} estado={e.estado} portal={e.tipo === "portal"} hub={hub} />
            {hub ? (
              <text x={x} y={y - 38} textAnchor="middle" className="malla-svg-est fuerte">
                {partir(e.corto).map((l, i) => <tspan key={i} x={x} dy={i ? 15 : 0}>{l}</tspan>)}
              </text>
            ) : (
              // la etiqueta de la próxima parada arranca fuera del anillo que la marca
              <text x={x + (proxima === e.id ? 9 : 3)} y={y - (proxima === e.id ? 22 : 17)}
                    transform={`rotate(-40 ${x + (proxima === e.id ? 9 : 3)} ${y - (proxima === e.id ? 22 : 17)})`}
                    className={`malla-svg-est ${e.estado === "hecha" ? "fuerte" : ""} ${e.tipo === "portal" ? "portal" : ""}`}>{e.corto}</text>
            )}
          </g>
        );
      })}
    </svg>
  );
}

function Marca({ x, y, color, estado, portal, hub }: { x: number; y: number; color: string; estado: EstadoEstacion; portal?: boolean; hub?: boolean }) {
  const lleno = estado === "hecha";
  const chulo = tinta(color) === color ? "#fff" : "#202729";
  if (portal) {
    return (
      <g>
        <rect x={x - 16} y={y - 12} width={32} height={24} rx={7} fill={lleno ? color : "#fff"} stroke={color} strokeWidth={4} />
        <text x={x} y={y + 4.5} textAnchor="middle" className="malla-svg-p" fill={lleno ? chulo : color === "#FAB62D" ? "#8A5A00" : color}>P</text>
      </g>
    );
  }
  const r = hub ? 15 : 10;
  return (
    <g>
      <circle cx={x} cy={y} r={r} fill={lleno ? color : "#fff"} stroke={hub ? "#202729" : color} strokeWidth={hub ? 5 : 4} />
      {estado === "en_curso" && <path d={`M ${x - r + 2} ${y} A ${r - 2} ${r - 2} 0 0 0 ${x + r - 2} ${y} Z`} fill={color} />}
      {lleno && <path d={`M ${x - r * 0.45} ${y} l ${r * 0.3} ${r * 0.32} l ${r * 0.55} ${-r * 0.62}`} fill="none" stroke={chulo} strokeWidth={2.4} strokeLinecap="round" strokeLinejoin="round" />}
    </g>
  );
}

function Leyenda() {
  const c = "#E4032F";
  return (
    <span className="malla-leyenda">
      <span><svg width="22" height="22" viewBox="-11 -11 22 22"><Marca x={0} y={0} color={c} estado="hecha" /></svg>Hecha</span>
      <span><svg width="22" height="22" viewBox="-11 -11 22 22"><Marca x={0} y={0} color={c} estado="en_curso" /></svg>En curso</span>
      <span><svg width="22" height="22" viewBox="-11 -11 22 22"><Marca x={0} y={0} color={c} estado="por_hacer" /></svg>Por hacer</span>
      <span><svg width="34" height="22" viewBox="-17 -11 34 22"><Marca x={0} y={0} color={c} estado="por_hacer" portal /></svg>Portal (sesión)</span>
    </span>
  );
}

// ------------------------------------------------------------ detalle de la estación
function Detalle({ t, e, m, ir, onCerrar }: { t: Troncal; e: Estacion; m: MallaDatos; ir: Ir; onCerrar: () => void }) {
  return (
    <div className="tarjeta malla-detalle" style={{ borderLeftColor: t.color }}>
      <div className="malla-detalle-cab">
        <div>
          <span className="malla-tnombre" style={{ color: tinta(t.color) }}>{t.troncal} · {t.enfoque}</span>
          <h2>{e.tema}</h2>
        </div>
        <button className="malla-cerrar" onClick={onCerrar} aria-label="Cerrar el detalle">×</button>
      </div>
      <p className="malla-chips">
        <span className={`malla-estado ${e.estado}`}>{ESTADO[e.estado]}{e.mejor_puntaje != null && e.estado !== "por_hacer" ? ` · tu mejor práctica: ${Math.round(e.mejor_puntaje * 100)} %` : ""}</span>
        {e.tipo === "portal" && e.modalidad && <span className="etiqueta">{MODALIDAD[e.modalidad]}</span>}
        <span className="etiqueta clara">{e.habilidad ? NOMBRE_HAB[e.habilidad] : "Todas las habilidades"}</span>
        <span className="etiqueta clara">Ciclo {e.ciclo}: {m.ciclos[String(e.ciclo)]}</span>
      </p>
      <p><b>Qué aprendes:</b> {e.que_aprendes}</p>
      {e.protocolos_detalle && e.protocolos_detalle.length > 0 && (
        <p><b>Protocolo del Manual v3:</b> {e.protocolos_detalle.map((p) => p.nombre).join(" · ")}</p>
      )}
      <div className="malla-acciones">
        {e.tipo === "portal" ? (
          <button className="btn" onClick={() => ir("sesiones")}>Ver sesiones y reservar</button>
        ) : e.habilidad ? (
          <button className="btn" onClick={() => ir(`practica/${e.habilidad}`)}>Practicar {NOMBRE_HAB[e.habilidad].toLowerCase()}</button>
        ) : null}
        {e.protocolos.map((p) => (
          <button key={p} className="btn claro" onClick={() => ir(`guias/${p}`)}>Ver la guía {e.protocolos.length > 1 ? p : ""}</button>
        ))}
      </div>
      <h3 className="malla-h3">Material para volver a la estación</h3>
      <ul className="malla-material">
        {e.material.map((x) => (
          <li key={x.url}>
            <span className={`malla-mat-tipo ${x.tipo}`}>{x.tipo === "pdf" ? "PDF" : "Clase"}</span>
            <span>
              <b>{x.titulo}</b>
              <small>{x.url} · <em>{m.aviso_material}</em></small>
            </span>
          </li>
        ))}
      </ul>
      <p className="sub">Fuente: {e.fuente}</p>
    </div>
  );
}

// ------------------------------------------------------------ una troncal en lista (para el celular)
function Ruta({ t, sel, proxima, onElegir }: { t: Troncal; sel: string | null; proxima?: string; onElegir: (id: string) => void }) {
  return (
    <div className="tarjeta malla-ruta">
      <p className="malla-tnombre" style={{ color: tinta(t.color) }}>{t.troncal} · {t.enfoque}</p>
      <p className="sub">{t.descripcion}</p>
      <ol style={{ ["--linea" as string]: t.color }}>
        {t.estaciones.map((e) => (
          <li key={e.id}>
            <button className={`malla-paso ${sel === e.id ? "activa" : ""}`} onClick={() => onElegir(e.id)}>
              <svg width="34" height="26" viewBox="-17 -13 34 26" aria-hidden><Marca x={0} y={0} color={t.color} estado={e.estado} portal={e.tipo === "portal"} /></svg>
              <span>
                <b>{e.tema}</b>{proxima === e.id && <span className="etiqueta roja malla-aqui">Próxima parada</span>}
                <small>{e.tipo === "portal" && e.modalidad ? `${MODALIDAD[e.modalidad]} · ` : e.protocolos.length ? "Protocolo del Manual · " : ""}{ESTADO[e.estado]}</small>
              </span>
            </button>
          </li>
        ))}
      </ol>
    </div>
  );
}

// ------------------------------------------------------------ acceso para el inicio (lo pone la sesión principal)
export function AccesoMalla({ ir }: { ir: Ir }) {
  const [m, setM] = useState<MallaDatos | null>(null);
  useEffect(() => { mallaApi.mia().then(setM).catch(() => setM(null)); }, []);
  return (
    <button className="tarjeta malla-acceso" onClick={() => ir(RUTA_MALLA)}>
      <span className="malla-acceso-ico" aria-hidden>
        <svg viewBox="0 0 40 40" width="40" height="40">
          <path d="M6 20 H34" stroke="#202729" strokeWidth="4" /><path d="M6 20 C14 20 14 8 22 8 H34" stroke="#E4032F" strokeWidth="4" fill="none" />
          <path d="M6 20 C14 20 14 32 22 32 H34" stroke="#FAB62D" strokeWidth="4" fill="none" />
          <circle cx="6" cy="20" r="4" fill="#fff" stroke="#202729" strokeWidth="3" /><circle cx="26" cy="8" r="3" fill="#E4032F" />
          <circle cx="26" cy="20" r="3" fill="#fff" stroke="#202729" strokeWidth="2" /><circle cx="26" cy="32" r="3" fill="#FAB62D" />
        </svg>
      </span>
      <span>
        <b>Malla</b>
        <small>{m?.proxima ? `Tu próxima parada: ${m.proxima.tema}` : "Tu mapa de estudios por troncales"}</small>
        {m && <small>{m.resumen.hechas} de {m.resumen.total} estaciones hechas</small>}
      </span>
    </button>
  );
}
