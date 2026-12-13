import { useEffect, useRef, useState, type FormEvent } from "react";
import { buscar, ruta, type RespuestaBusqueda } from "../api_buscador";
import { Volver } from "../componentes";
import "../estilos_buscador.css";

const RAPIDAS = ["Ciudadano agresivo", "Persona mayor", "Incendio", "Se cayó la plataforma", "Persona sorda"];

// Quita tildes sin cambiar el largo del texto, para poder resaltar en el texto original.
const base = (s: string) => Array.from(s).map((ch) => ch.normalize("NFD")[0].toLowerCase()).join("");

function Resaltado({ texto, terminos }: { texto: string; terminos: string[] }) {
  if (!terminos.length) return <>{texto}</>;
  const partes = texto.split(/([\p{L}\p{N}]+)/u);
  return (
    <>
      {partes.map((p, i) => {
        const w = base(p);
        const si = w.length > 2 && terminos.some((t) => w === t || (t.length >= 4 && w.startsWith(t)) || (w.length >= 5 && t.startsWith(w)));
        return si ? <mark key={i}>{p}</mark> : <span key={i}>{p}</span>;
      })}
    </>
  );
}

/**
 * Caja de búsqueda con los resultados debajo. Busca en el Manual v3 (protocolos y guías) y en los paquetes
 * de entidad. Cada búsqueda queda contada por entidad y por tema, nunca con el nombre de quien buscó.
 *
 * Uso en el inicio del cuidador: `<Buscador ir={ir} />` (muestra 3 resultados y un «ver todos»).
 * Pantalla completa: `#/buscar` o `#/buscar/<consulta>`.
 */
export function Buscador({ ir, completo = false, inicial = "" }: { ir: (r: string) => void; completo?: boolean; inicial?: string }) {
  const [q, setQ] = useState(inicial);
  const [r, setR] = useState<RespuestaBusqueda | null>(null);
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState("");
  const caja = useRef<HTMLInputElement>(null);

  const correr = async (texto: string, registrar = true) => {
    const t = texto.trim();
    if (t.length < 2) { caja.current?.focus(); return; }
    setCargando(true); setError("");
    try { setR(await buscar(t, registrar)); } catch (e) { setError((e as Error).message); setR(null); } finally { setCargando(false); }
  };
  // Al llegar desde «ver todos», la búsqueda ya quedó registrada: se repite sin contarla otra vez.
  useEffect(() => { if (inicial) correr(inicial, false); }, [inicial]); // eslint-disable-line react-hooks/exhaustive-deps

  const enviar = (e: FormEvent) => { e.preventDefault(); correr(q); };
  const rapida = (t: string) => { setQ(t); correr(t); };
  const max = completo ? 8 : 3;
  const lista = r?.resultados.slice(0, max) ?? [];

  return (
    <section className={`tarjeta bus ${completo ? "completo" : ""}`} aria-label="Buscador de manuales y protocolos">
      <form role="search" className="bus-form" onSubmit={enviar}>
        <label htmlFor="bus-q" className="bus-titulo">¿Qué necesitas resolver?</label>
        <div className="bus-caja">
          <svg className="bus-lupa" viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5" /><path d="M15.5 15.5 21 21" /></svg>
          <input id="bus-q" ref={caja} type="search" value={q} onChange={(e) => setQ(e.target.value)} maxLength={200}
            placeholder="Ej.: ciudadano agresivo, incendio…" autoComplete="off" enterKeyHint="search" />
          <button className="btn chico" type="submit" disabled={cargando}>{cargando ? "Buscando…" : "Buscar"}</button>
        </div>
      </form>

      {!r && !cargando && (
        <div className="bus-rapidas" aria-label="Búsquedas rápidas">
          {RAPIDAS.map((t) => <button key={t} type="button" onClick={() => rapida(t)}>{t}</button>)}
        </div>
      )}

      {error && <p className="sub" role="alert">No pudimos buscar: {error}</p>}

      {r && (
        <div className="bus-res" aria-live="polite">
          <p className="bus-cuenta">
            {r.total ? <><b>{r.total}</b> {r.total === 1 ? "resultado" : "resultados"} para «{r.consulta}»</> : <>Nada para «{r.consulta}»</>}
            {r.tema !== "Sin tema reconocido" && <> · tema: <b>{r.tema}</b></>}
          </p>
          {lista.map((x) => (
            <article key={x.id} className={`bus-item ${x.tipo}`}>
              <span className={`bus-tipo ${x.tipo}`}>{x.tipo === "protocolo" ? "Manual v3" : "Tu entidad y el Distrito"}</span>
              <h4><Resaltado texto={x.titulo} terminos={r.terminos} /></h4>
              <p><Resaltado texto={x.fragmento} terminos={r.terminos} /></p>
              <p className="bus-fuente">{x.fuente}</p>
              <div className="bus-acciones">
                <button className="btn chico" onClick={() => ir(ruta(x.vista))}>{x.accion}</button>
                {x.practica && <button className="btn claro chico" onClick={() => ir(ruta(x.practica!))}>Practicar · {x.habilidad_nombre}</button>}
              </div>
            </article>
          ))}
          {!r.total && (
            <div className="bus-nada">
              <p><b>No está en el Manual ni en los paquetes todavía.</b> Tu búsqueda quedó anotada, sin tu nombre, para que la Secretaría cree ese contenido.</p>
              <button className="btn chico" onClick={() => ir("ayuda")}>Pedir ayuda en caliente</button>
            </div>
          )}
          {!completo && r.total > max && (
            <button className="btn claro chico ancho" onClick={() => ir(`buscar/${encodeURIComponent(r.consulta)}`)}>Ver los {r.total} resultados</button>
          )}
        </div>
      )}
      <p className="bus-privacidad">Lo que buscas se cuenta por entidad y por tema, nunca con tu nombre.</p>
    </section>
  );
}

/** Vista de pantalla completa: `#/buscar` y `#/buscar/<consulta>`. */
export function BuscarVista({ ir, param }: { ir: (r: string) => void; param?: string }) {
  let inicial = "";
  try { inicial = param ? decodeURIComponent(param) : ""; } catch { inicial = param ?? ""; }
  return (
    <>
      <Volver onClick={() => ir("inicio")} />
      <div style={{ marginTop: 8 }}><span className="etiqueta roja">Manual y protocolos</span></div>
      <p className="titulo-grande">Buscador</p>
      <p className="sub">El Manual Distrital de Servicio a la Ciudadanía v3, sus guías y lo que sabemos de cada entidad, en un solo lugar.</p>
      <Buscador ir={ir} completo inicial={inicial} key={inicial} />
    </>
  );
}
