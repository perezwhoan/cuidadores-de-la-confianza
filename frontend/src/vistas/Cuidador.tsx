import { useEffect, useState } from "react";
import { api, NOMBRE_HAB, type Habilidad, type Recomendacion, type Yo } from "../api";
import { Cargando, Falla, Progreso, Volver, pct1 } from "../componentes";
import { RetoInicio } from "./Reto";
import { AccesoRespira, AvatarPasaporte, AvatarSaludo } from "./Bienestar";
import { Buscador } from "./Buscador";
import { AccesoMalla } from "./Malla";
import { AmadorSVG } from "./Avatar";

const HABS: Habilidad[] = ["tecnica", "socioemocional", "estrategica"];

export function Inicio({ yo, ir }: { yo: Yo; ir: (r: string) => void }) {
  const [rec, setRec] = useState<Recomendacion | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { api<Recomendacion>("/yo/recomendaciones").then(setRec).catch((e) => setError(e.message)); }, []);
  const c = yo.certificacion;
  const nombre = yo.nombre.split(" ")[0];

  return (
    <>
      <AvatarSaludo ir={ir} />
      <span className="portal-nombre">Portal de Cuidadores de la Confianza</span>
      <p className="titulo-grande">¡Hola, {nombre}!</p>
      <div className="fila" style={{ gap: 14, margin: "6px 0 2px" }}>
        <div><span className="cifra roja">{yo.racha}</span> <span className="sub">días seguidos</span></div>
        <div><span className="cifra verde">{yo.puntos}</span> <span className="sub">puntos</span></div>
      </div>

      {/* Portal: buscador arriba y tres botones en caliente (comentarios C2 y C3 del equipo) */}
      <Buscador ir={ir} />
      <nav className="calientes" aria-label="Accesos rápidos">
        <button className="caliente" onClick={() => ir("guias")}><i aria-hidden="true">G</i><b>Guías</b><span>Los protocolos del Manual, paso a paso</span></button>
        <button className="caliente malla" onClick={() => ir("malla")}><i aria-hidden="true">M</i><b>Malla</b><span>Tu ruta de estudio y tu próxima parada</span></button>
        <button className="caliente amador" onClick={() => ir("amador")}><i aria-hidden="true"><AmadorSVG tam={34} animado={false} /></i><b>Amador</b><span>El embajador te ayuda en una situación difícil</span></button>
      </nav>
      <AccesoMalla ir={ir} />
      <AccesoRespira ir={ir} />

      {/* Práctica del día: lo principal */}
      <div className="tarjeta roja">
        <span className="etiqueta" style={{ background: "#fff", color: "var(--rojo)" }}>Práctica del día · 5 min</span>
        {error && <p>{error}</p>}
        {!rec && !error && <p>Buscando tu práctica…</p>}
        {rec && (
          <>
            <h2 style={{ marginTop: 10, fontSize: 22 }}>Hoy: {rec.habilidad_lo}</h2>
            <p style={{ opacity: .95 }}>{rec.motivo}</p>
            <button className="btn amarillo ancho" style={{ marginTop: 10 }} onClick={() => ir(`practica/${rec.habilidad}`)}>
              Practicar con un caso real
            </button>
            <button className="btn claro ancho" style={{ marginTop: 10 }} onClick={() => ir(`conversa/${rec.habilidad}`)}>Practicar conversando</button>
          </>
        )}
      </div>

      {yo.repasos_pendientes > 0 && (
        <div className="tarjeta amarilla fila entre">
          <div><b>Tienes {yo.repasos_pendientes} repaso{yo.repasos_pendientes > 1 ? "s" : ""}</b><br /><span style={{ fontSize: 13 }}>Para que no se te olvide lo que aprendiste.</span></div>
          <button className="btn negro chico" onClick={() => ir("repaso")}>Repasar</button>
        </div>
      )}

      <div className="tarjeta">
        <div className="fila entre"><h3>Tu certificación {new Date().getFullYear()}</h3>{c.certificado ? <span className="etiqueta verde">Certificado</span> : <span className="etiqueta clara">Te falta{c.faltan > 1 ? "n" : ""} {c.faltan}</span>}</div>
        <Progreso valor={(c.sesiones_vigencia / c.requeridas) * 100} />
        <p className="sub">{c.sesiones_vigencia} de {c.requeridas} sesiones · vence el 31 de diciembre. La próxima: Miércoles de Servicio.</p>
      </div>

      <RetoInicio ir={ir} />

      <div className="tarjeta">
        <h3>Tus habilidades</h3>
        {HABS.map((h) => (
          <div className="habilidad" key={h}>
            <div className="fila entre"><b>{NOMBRE_HAB[h]}</b><span className="nivel">Nivel {yo.niveles[h]?.nombre ?? "Reconocer"}</span></div>
            <Progreso valor={(rec?.dominio[h] ?? 0) * 100} color={(rec?.dominio[h] ?? 0) < 0.6 ? "rojo" : undefined} />
          </div>
        ))}
        <p className="sub" style={{ fontSize: 12.5 }}>Con 80 % sostenido subes de nivel y no repites lo que ya dominas.</p>
      </div>

      <div className="grilla">
        <button className="acceso" onClick={() => ir("ayuda")}><b>Ayuda en caliente</b><span>¿Qué hago ya? Tarjeta de decisión</span></button>
        <button className="acceso" onClick={() => ir("trayectoria")}><b>Mi trayectoria</b><span>Tu pasaporte del Cuidador</span></button>
        <button className="acceso" onClick={() => ir("reporte")}><b>Me pasó esto</b><span>Cuéntalo y ayuda a mejorar</span></button>
        <button className="acceso" onClick={() => ir("embajadores")}><b>Embajadores</b><span>Lo que hace todo el Distrito</span></button>
      </div>

      <div className="tarjeta" style={{ marginTop: 14 }}>
        <div className="fila entre"><h3>Tus insignias</h3><button className="volver" onClick={() => ir("trayectoria")}>Mi trayectoria →</button></div>
        {yo.insignias.length ? yo.insignias.map((i) => <span className="insignia" key={i.codigo}><i />{i.nombre}</span>) : <p className="sub">Haz tu primera práctica para ganar la primera.</p>}
      </div>
    </>
  );
}

interface TrayectoriaData {
  sesiones: { fecha: string; titulo: string; modalidad: string; habilidad: string; organiza: string }[];
  practicas: { id: number; fecha: string; protocolo: string; habilidad: Habilidad; puntaje: number }[];
  certificacion: Yo["certificacion"];
  dominio: Record<Habilidad, number | null>;
  pasaporte: { titular: string; nota: string };
}

export function Trayectoria({ ir, yo }: { ir: (r: string) => void; yo: Yo }) {
  const [d, setD] = useState<TrayectoriaData | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { api<TrayectoriaData>("/yo/trayectoria").then(setD).catch((e) => setError(e.message)); }, []);
  if (error) return <Falla msg={error} />;
  if (!d) return <Cargando />;
  return (
    <>
      <Volver onClick={() => ir("inicio")} />
      <div className="tarjeta negra">
        <AvatarPasaporte />
        <span className="etiqueta roja">Pasaporte del Cuidador</span>
        <h2 style={{ marginTop: 10 }}>{d.pasaporte.titular}</h2>
        <p style={{ opacity: .85 }}>{d.pasaporte.nota}</p>
        <div className="fila" style={{ gap: 16, marginTop: 8 }}>
          {HABS.map((h) => <div key={h}><div style={{ fontSize: 12, opacity: .8 }}>{NOMBRE_HAB[h]}</div><b>{yo.niveles[h]?.nombre}</b> · {pct1(d.dominio[h])}</div>)}
        </div>
      </div>
      <div className="tarjeta">
        <h3>Sesiones ({d.sesiones.length})</h3>
        {d.sesiones.map((s, i) => <p key={i}><b>{s.fecha}</b> · {s.titulo} <span className="sub">({s.organiza === "SG" ? "Secretaría General" : `organizada por ${s.organiza}`})</span></p>)}
        {!d.sesiones.length && <p className="sub">Aún no hay sesiones registradas este año.</p>}
      </div>
      <div className="tarjeta">
        <h3>Prácticas recientes</h3>
        {d.practicas.map((p) => (
          <div key={p.id} className="fila entre" style={{ padding: "6px 0", borderBottom: "1px solid var(--gris-claro)" }}>
            <span style={{ fontSize: 14 }}>{p.protocolo}<br /><span className="sub" style={{ fontSize: 12 }}>{p.fecha} · {NOMBRE_HAB[p.habilidad]}</span></span>
            <b className={p.puntaje >= 0.8 ? "ok" : ""}>{pct1(p.puntaje)}</b>
          </div>
        ))}
      </div>
    </>
  );
}

interface Embajada { entidades: { id: string; nombre: string; mision: string; microcharla: string; tramites: string[]; logros: { titulo: string; valor: string; texto: string; es_ejemplo: boolean }[] }[]; insignia_nueva: { nombre: string } | null }

export function Embajadores({ ir }: { ir: (r: string) => void }) {
  const [d, setD] = useState<Embajada | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { api<Embajada>("/logros").then(setD).catch((e) => setError(e.message)); }, []);
  if (error) return <Falla msg={error} />;
  if (!d) return <Cargando />;
  return (
    <>
      <Volver onClick={() => ir("inicio")} />
      <p className="titulo-grande">Embajadores del Distrito</p>
      <p className="sub">Quien lleva la chaqueta orienta sobre todo el Distrito, como el colombiano afuera es embajador de su país. Así sabes qué hace cada entidad y a dónde remitir.</p>
      {d.insignia_nueva && <div className="aviso" style={{ margin: "10px 0" }}>Ganaste la insignia <b>{d.insignia_nueva.nombre}</b>.</div>}
      {d.entidades.map((e) => (
        <div className="tarjeta" key={e.id}>
          <span className="etiqueta roja">{e.id === "SDM" ? "Movilidad" : e.id === "UAECOBB" ? "Bomberos" : e.id}</span>
          <h3 style={{ marginTop: 8 }}>{e.nombre}</h3>
          <p>{e.mision}</p>
          <p className="sub"><b>Microcharla:</b> {e.microcharla}</p>
          {e.logros.map((l, i) => <div className="aviso" key={i} style={{ marginTop: 8 }}><b>{l.titulo}:</b> {l.valor} · {l.texto} {l.es_ejemplo && <em>(ejemplo)</em>}</div>)}
          <details style={{ marginTop: 8 }}><summary style={{ cursor: "pointer", fontWeight: 800 }}>Trámites frecuentes</summary><ul>{e.tramites.map((t, i) => <li key={i}>{t}</li>)}</ul></details>
        </div>
      ))}
    </>
  );
}
