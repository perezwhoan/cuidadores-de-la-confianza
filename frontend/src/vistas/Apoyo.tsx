import { useEffect, useState } from "react";
import { API, api, NOMBRE_HAB, type Guia, type Habilidad } from "../api";
import { Cargando, Falla, Volver } from "../componentes";
import { AccesoRespira } from "./Bienestar";

export function Guias({ ir, casoId }: { ir: (r: string) => void; casoId?: string }) {
  const [gs, setGs] = useState<Guia[] | null>(null);
  const [filtro, setFiltro] = useState<Habilidad | "">("");
  const [error, setError] = useState("");
  useEffect(() => { api<Guia[]>("/guias").then(setGs).catch((e) => setError(e.message)); }, []);
  if (error) return <Falla msg={error} />;
  if (!gs) return <Cargando />;

  const g = casoId ? gs.find((x) => x.caso_id === casoId) : null;
  if (g) {
    return (
      <>
        <Volver onClick={() => ir("guias")}>← Todas las guías</Volver>
        <div className="tarjeta roja">
          <span className="etiqueta" style={{ background: "#fff", color: "var(--rojo)" }}>{NOMBRE_HAB[g.habilidad]}</span>
          <h2 style={{ marginTop: 10 }}>{g.protocolo}</h2>
          <p style={{ opacity: .92 }}>{g.poblacion}</p>
        </div>
        {g.video && (
          <div className="tarjeta" style={{ padding: 8 }}>
            <video src={`${API}${g.video}`} controls playsInline style={{ width: "100%", borderRadius: 12 }} />
          </div>
        )}
        <div className="tarjeta">
          <h3>Paso a paso</h3>
          <ol className="pasos">{g.pasos.map((p, i) => <li key={i}>{p}</li>)}</ol>
        </div>
        <div className="tarjeta">
          <h3>Lo que no se hace</h3>
          <ul className="no-hacer">{g.no_hacer.map((p, i) => <li key={i}>{p}</li>)}</ul>
          <p className="sub" style={{ fontSize: 12 }}>Fuente: Manual de Servicio a la Ciudadanía v3 · {g.fuente}</p>
        </div>
        <button className="btn ancho" onClick={() => ir(`practica/${g.habilidad}`)}>Practicar ahora</button>
      </>
    );
  }

  const lista = gs.filter((x) => !filtro || x.habilidad === filtro);
  return (
    <>
      <Volver onClick={() => ir("inicio")} />
      <p className="titulo-grande">Guías visuales</p>
      <p className="sub">Los protocolos del Manual de Servicio v3, para abrir en la atención real.</p>
      <div className="tabs">
        {(["", "tecnica", "socioemocional", "estrategica"] as const).map((h) => (
          <button key={h || "todas"} className={`btn chico ${filtro === h ? "negro" : "claro"}`} onClick={() => setFiltro(h)}>{h ? NOMBRE_HAB[h] : "Todas"}</button>
        ))}
      </div>
      {lista.map((x) => (
        <button key={x.caso_id} className="acceso" style={{ width: "100%", margin: "10px 0" }} onClick={() => ir(`guias/${x.caso_id}`)}>
          <b>{x.protocolo}</b>
          <span>{x.poblacion}{x.video ? " · con video" : ""}</span>
        </button>
      ))}
    </>
  );
}

interface Tarjeta { protocolo: string; fuente: string; caso_id: string; pasos: string[]; que_no_hacer: string[]; cuando_escalar: string; aviso: string }

export function Ayuda({ ir }: { ir: (r: string) => void }) {
  const [texto, setTexto] = useState("");
  const [t, setT] = useState<Tarjeta | null>(null);
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState("");
  const pedir = async () => {
    setCargando(true); setError("");
    try { setT(await api<Tarjeta>("/ayuda", { body: { situacion: texto } })); } catch (e) { setError((e as Error).message); }
    setCargando(false);
  };
  return (
    <>
      <Volver onClick={() => ir("inicio")} />
      <p className="titulo-grande">Ayuda en caliente</p>
      <AccesoRespira ir={ir} origen="ayuda" />
      {!t && (
        <>
          <p className="sub">Describe en una frase lo que está pasando. Te devuelvo la tarjeta del protocolo que aplica.</p>
          <textarea value={texto} onChange={(e) => setTexto(e.target.value)} placeholder="Ej.: llegaron 200 personas más de las que esperábamos y la fila está saliendo a la calle" />
          {error && <Falla msg={error} />}
          <button className="btn ancho" style={{ marginTop: 12 }} disabled={cargando || texto.trim().length < 10} onClick={pedir}>{cargando ? "Buscando el protocolo…" : "¿Qué hago?"}</button>
        </>
      )}
      {t && (
        <>
          <div className="tarjeta negra">
            <span className="etiqueta roja">Protocolo</span>
            <h3 style={{ marginTop: 8 }}>{t.protocolo}</h3>
          </div>
          <div className="tarjeta"><h3>Haz esto</h3><ol className="pasos">{t.pasos.map((p, i) => <li key={i}>{p}</li>)}</ol></div>
          <div className="tarjeta"><h3>No hagas esto</h3><ul className="no-hacer">{t.que_no_hacer.map((p, i) => <li key={i}>{p}</li>)}</ul></div>
          <div className="tarjeta amarilla"><b>Cuándo escalar:</b> {t.cuando_escalar}</div>
          <p className="sub" style={{ fontSize: 12 }}>{t.aviso} Fuente: Manual v3 · {t.fuente}</p>
          <div className="grilla">
            <button className="btn claro" onClick={() => ir(`guias/${t.caso_id}`)}>Ver la guía</button>
            <button className="btn" onClick={() => { setT(null); setTexto(""); }}>Otra situación</button>
          </div>
        </>
      )}
    </>
  );
}

export function Reporte({ ir, alTerminar }: { ir: (r: string) => void; alTerminar: () => void }) {
  const [texto, setTexto] = useState("");
  const [r, setR] = useState<{ tipo: string; habilidad: string; resumen: string; gracias: string; insignia_nueva: { nombre: string } | null } | null>(null);
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState("");
  const enviar = async () => {
    setCargando(true); setError("");
    try { setR(await api("/reportes", { body: { texto } })); alTerminar(); } catch (e) { setError((e as Error).message); }
    setCargando(false);
  };
  return (
    <>
      <Volver onClick={() => ir("inicio")} />
      <p className="titulo-grande">Me pasó esto</p>
      {!r ? (
        <>
          <p className="sub">Cuéntanos una situación difícil o una falla de un trámite o una plataforma. Sin nombres ni datos del ciudadano. Con esto la Secretaría sabe qué entrenar y qué arreglar.</p>
          <textarea value={texto} onChange={(e) => setTexto(e.target.value)} placeholder="Ej.: el botón de pago de la plataforma se cae a mitad del trámite" />
          {error && <Falla msg={error} />}
          <button className="btn ancho" style={{ marginTop: 12 }} disabled={cargando || texto.trim().length < 10} onClick={enviar}>{cargando ? "Enviando…" : "Enviar"}</button>
        </>
      ) : (
        <div className="tarjeta celebra">
          <span className={`etiqueta ${r.tipo === "tecnico" ? "" : "roja"}`}>{r.tipo === "tecnico" ? "Falla técnica" : "Situación de atención"}</span>
          <p style={{ marginTop: 12 }}>{r.gracias}</p>
          <p className="sub">Quedó como: «{r.resumen}»</p>
          {r.insignia_nueva && <span className="insignia"><i />{r.insignia_nueva.nombre}</span>}
          <div style={{ marginTop: 14 }}><button className="btn" onClick={() => ir("inicio")}>Volver al inicio</button></div>
        </div>
      )}
    </>
  );
}
