// Frente «reto»: Tu posición (paso 5 del ciclo), encuesta antes y después (CC-01),
// asistencia con código o QR que reemplaza el Forms, y reservas de cupo en lo presencial.
import { useEffect, useMemo, useRef, useState, type FormEvent } from "react";
import { getPerfil, type Yo } from "../api";
import {
  MODALIDAD, retoApi, type Agenda, type EstadoEncuesta, type Gestion, type Lugar, type PanelSesion, type Posicion,
  type ResultadoAsistencia, type SesionAg,
} from "../api_reto";
import { Cargando, Falla, Volver } from "../componentes";
import { matrizQR, rutaQR } from "../qr_reto";
import "../estilos_reto.css";

type Ir = (r: string) => void;
export const RUTAS_RETO = ["posicion", "sesiones", "asistencia", "sesion"];

const hoyISO = () => new Date().toLocaleDateString("en-CA", { timeZone: "America/Bogota" });
const pct0 = (v: number | null | undefined) => (v == null ? "—" : `${Math.round(v)} %`);
const dom0 = (v: number | null | undefined) => (v == null ? "—" : `${Math.round(v * 100)} %`);
function fechaLarga(iso: string, hoy: string) {
  if (iso === hoy) return "Hoy";
  const d = new Date(`${iso}T12:00:00`);
  const t = d.toLocaleDateString("es-CO", { weekday: "long", day: "numeric", month: "long" });
  return t.charAt(0).toUpperCase() + t.slice(1);
}
const formatoCodigo = (c: string) => `${c.slice(0, 3)} ${c.slice(3)}`;
const urlAsistencia = (c: string) => `${window.location.origin}${window.location.pathname}#/asistencia/${c}`;

// ============================================================ enrutador de las vistas del frente
export function Reto({ vista, param, yo, ir, alCambiar }: { vista: string; param?: string; yo: Yo; ir: Ir; alCambiar: () => void }) {
  if (vista === "posicion") return <TuPosicion ir={ir} />;
  if (vista === "sesion" && param) return <PantallaSesion id={Number(param)} ir={ir} yo={yo} />;
  if (yo.rol !== "cuidador") return <Organizador ir={ir} yo={yo} />;
  return <Sesiones ir={ir} codigoQR={vista === "asistencia" ? param : undefined} alCambiar={alCambiar} />;
}

// ============================================================ en el inicio del cuidador: encuesta + dos tarjetas
const claveOmitida = (m: string) => `encuesta-omitida:${getPerfil()}:${m}`;

export function RetoInicio({ ir }: { ir: Ir }) {
  const [enc, setEnc] = useState<EstadoEncuesta | null>(null);
  const [pos, setPos] = useState<Posicion | null>(null);
  const [agenda, setAgenda] = useState<Agenda | null>(null);
  useEffect(() => {
    retoApi.encuesta().then(setEnc).catch(() => undefined);
    retoApi.posicion().then(setPos).catch(() => undefined);
    retoApi.sesiones().then(setAgenda).catch(() => undefined);
  }, []);
  const pedir = enc?.pedir && localStorage.getItem(claveOmitida(enc.pedir)) !== hoyISO() ? enc : null;
  const proxima = agenda?.sesiones.find((s) => !s.asisti && s.modalidad !== "curso");
  const abierta = agenda?.sesiones.find((s) => s.registro_abierto && !s.asisti);

  return (
    <>
      {pedir && <Encuesta estado={pedir} alCerrar={() => setEnc(null)} />}
      {pos && <TarjetaPosicion p={pos} ir={ir} />}
      {agenda && (
        <div className={`tarjeta rt-tarjeta-asistencia ${abierta ? "rt-viva" : ""}`}>
          <div className="fila entre">
            <span className="etiqueta">{abierta ? "Registro abierto ahora" : "Sesiones y asistencia"}</span>
            <span className="sub" style={{ fontSize: 12 }}>Sin Forms</span>
          </div>
          {abierta ? (
            <>
              <h3 style={{ margin: "10px 0 4px" }}>¿Estás en «{abierta.titulo.split(" · ")[1] ?? abierta.titulo}»?</h3>
              <p className="sub" style={{ marginTop: 0 }}>Escribe el código que está en pantalla y tu asistencia queda registrada.</p>
              <button className="btn ancho" onClick={() => ir("sesiones")}>Registrar mi asistencia</button>
            </>
          ) : (
            <>
              {proxima && (
                <p style={{ margin: "10px 0 6px" }}>
                  <b>Próxima:</b> {proxima.titulo}<br />
                  <span className="sub">{fechaLarga(proxima.fecha, agenda.hoy)} · {proxima.hora} · {MODALIDAD[proxima.modalidad]}</span>
                </p>
              )}
              <div className="fila" style={{ gap: 8, flexWrap: "wrap" }}>
                <button className="btn negro chico" onClick={() => ir("sesiones")}>Ver sesiones y reservar</button>
                <button className="btn claro chico" onClick={() => ir("sesiones")}>Tengo un código</button>
              </div>
            </>
          )}
        </div>
      )}
    </>
  );
}

function frasePrincipal(p: Posicion): { titulo: string; detalle: string } {
  const l = p.en_mi_entidad.practicas;
  if (!p.suficiente || !l) return { titulo: "Compite contigo", detalle: p.mensajes[0] ?? "" };
  if (p.yo.practicas_mes === 0) return { titulo: "Arranca hoy", detalle: `Una práctica te pone en la tabla de ${p.entidad.nombre}.` };
  if (l.mitad_de_arriba) return { titulo: `Top ${l.top_pct} %`, detalle: `en prácticas del mes en ${p.entidad.nombre}` };
  return { titulo: `A ${l.falta} práctica${(l.falta ?? 0) > 1 ? "s" : ""}`, detalle: "de la mitad de arriba de tu equipo" };
}

function TarjetaPosicion({ p, ir }: { p: Posicion; ir: Ir }) {
  const f = frasePrincipal(p);
  const ent = p.mi_entidad as Posicion["entidades"][number];
  const max = Math.max(ent.practicas_por_persona ?? 0, p.distrito.practicas_por_persona ?? 0, 0.1);
  return (
    <button className="tarjeta rt-pos-tarjeta" onClick={() => ir("posicion")} aria-label="Ver tu posición completa">
      <div className="fila entre"><span className="etiqueta roja">Tu posición</span><span className="rt-flecha" aria-hidden>→</span></div>
      <div className="rt-pos-titulo"><b>{f.titulo}</b> <span>{f.detalle}</span></div>
      {ent.practicas_por_persona != null && (
        <div className="rt-mini">
          <MiniBarra etiqueta={p.entidad.nombre} valor={ent.practicas_por_persona} max={max} clase="rojo" />
          <MiniBarra etiqueta="Distrito" valor={p.distrito.practicas_por_persona ?? 0} max={max} clase="gris" />
          <span className="sub" style={{ fontSize: 12 }}>Prácticas por persona en el mes · sin nombres</span>
        </div>
      )}
    </button>
  );
}

function MiniBarra({ etiqueta, valor, max, clase, texto }: { etiqueta: string; valor: number; max: number; clase: string; texto?: string }) {
  return (
    <div className="rt-minibarra">
      <span>{etiqueta}</span>
      <i><b className={clase} style={{ width: `${Math.max(4, (valor / max) * 100)}%` }} /></i>
      <em>{texto ?? valor.toLocaleString("es-CO")}</em>
    </div>
  );
}

// ============================================================ encuesta: una pregunta, un toque, saltable
const CARAS = ["😟", "🙁", "😐", "🙂", "😄"];

function Encuesta({ estado, alCerrar, alResponder }: { estado: EstadoEncuesta; alCerrar: () => void; alResponder?: () => void }) {
  const [enviando, setEnviando] = useState<number | null>(null);
  const [gracias, setGracias] = useState(false);
  const [error, setError] = useState("");
  const momento = estado.pedir as "antes" | "despues";
  const responder = (n: number) => {
    setEnviando(n);
    retoApi.responderEncuesta(momento, n)
      .then(() => { setGracias(true); alResponder?.(); setTimeout(alCerrar, 2200); })
      .catch((e) => { setError(e.message); setEnviando(null); });
  };
  const omitir = () => { localStorage.setItem(claveOmitida(momento), hoyISO()); alCerrar(); };
  return (
    <div className="rt-velo" role="dialog" aria-modal="true" aria-labelledby="rt-enc-preg">
      <div className="rt-hoja">
        {gracias ? (
          <div className="rt-gracias">
            <div className="rt-check" aria-hidden>✓</div>
            <h3>¡Gracias!</h3>
            <p className="sub">Tu respuesta se suma sin tu nombre al indicador de satisfacción de los servidores (CC-01).</p>
          </div>
        ) : (
          <>
            <div className="fila entre">
              <span className="etiqueta roja">{momento === "antes" ? "Antes de empezar" : "Ahora, después"}</span>
              <button className="volver" onClick={omitir}>Ahora no</button>
            </div>
            {estado.motivo && <p className="sub" style={{ margin: "10px 0 0" }}>{estado.motivo}</p>}
            <h2 id="rt-enc-preg" className="rt-pregunta">{estado.pregunta}</h2>
            <div className="rt-escala">
              {estado.opciones.map((o, i) => (
                <button key={o} className={`rt-opcion ${enviando === i + 1 ? "activa" : ""}`} disabled={enviando != null} onClick={() => responder(i + 1)}>
                  <span className="rt-cara" aria-hidden>{CARAS[i]}</span>
                  <b>{i + 1}</b>
                  <small>{o}</small>
                </button>
              ))}
            </div>
            {error && <p style={{ color: "var(--rojo)" }}>{error}</p>}
            <p className="sub rt-nota">
              {momento === "antes" ? "Es la misma pregunta que te haremos después, para saber si el entrenamiento cambia algo." :
                `Al comienzo respondiste ${estado.antes ?? "—"} de 5.`} Solo se reporta agregado.
            </p>
          </>
        )}
      </div>
    </div>
  );
}

// ============================================================ Tu posición: vista completa
function FilaLugar({ titulo, valor, lugar, unidad }: { titulo: string; valor: string; lugar?: Lugar; unidad: "practicas" | "dominio" | "dias" }) {
  let chip = <span className="rt-chip gris">Sin comparar aún</span>;
  if (lugar?.mitad_de_arriba) chip = <span className="rt-chip verde">Top {lugar.top_pct} %</span>;
  else if (lugar) {
    const u = unidad === "practicas" ? `práctica${(lugar.falta ?? 0) > 1 ? "s" : ""}` : unidad === "dominio" ? "puntos" : `día${(lugar.falta ?? 0) > 1 ? "s" : ""}`;
    chip = <span className="rt-chip amarillo">A {lugar.falta} {u} de la mitad de arriba</span>;
  }
  const med = lugar ? (unidad === "dominio" ? `${Math.round(lugar.mediana * 100)} %` : `${lugar.mediana.toLocaleString("es-CO")}`) : null;
  return (
    <div className="rt-lugar">
      <div><span className="sub">{titulo}</span><b className="rt-valor">{valor}</b>{med && <span className="sub rt-med">La mitad de tu equipo: {med}</span>}</div>
      {chip}
    </div>
  );
}

function Comparar({ titulo, a, b, max, fmt, nombreA }: { titulo: string; a: number | null; b: number | null; max: number; fmt: (v: number | null) => string; nombreA: string }) {
  const igual = a != null && b != null && fmt(a) === fmt(b);
  const dif = a == null || b == null ? null : igual ? ["igual", "Igual que el Distrito"] : a > b ? ["arriba", "Por encima del Distrito"] : ["abajo", "Por debajo del Distrito"];
  return (
    <div className="rt-comparar">
      <div className="rt-comparar-tit"><b>{titulo}</b>{dif && <span className={`rt-dif ${dif[0]}`}>{dif[1]}</span>}</div>
      <MiniBarra etiqueta={nombreA} valor={a ?? 0} max={max} clase="rojo" texto={fmt(a)} />
      <MiniBarra etiqueta="Distrito" valor={b ?? 0} max={max} clase="gris" texto={fmt(b)} />
    </div>
  );
}

function TuPosicion({ ir }: { ir: Ir }) {
  const [p, setP] = useState<Posicion | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { retoApi.posicion().then(setP).catch((e) => setError(e.message)); }, []);
  if (error) return <Falla msg={error} />;
  if (!p) return <Cargando />;
  const ent = p.mi_entidad as Posicion["entidades"][number];
  const f = frasePrincipal(p);
  const maxPp = Math.max(...p.entidades.map((e) => e.practicas_por_persona ?? 0), p.distrito.practicas_por_persona ?? 0, 0.1);
  return (
    <div className="rt-posicion">
      <Volver onClick={() => ir("inicio")} />
      <span className="etiqueta roja">Paso 5 del ciclo · Te comparas</span>
      <p className="titulo-grande">Tu posición</p>
      <p className="sub" style={{ marginTop: 0 }}>{p.privacidad}</p>

      <div className="tarjeta roja rt-hero">
        <div className="rt-hero-titulo">{f.titulo}</div>
        <div className="rt-hero-detalle">{f.detalle}</div>
        <ul className="rt-mensajes">{p.mensajes.map((m, i) => <li key={i}>{m}</li>)}</ul>
        <button className="btn amarillo ancho" onClick={() => ir("practica")}>Hacer una práctica ahora</button>
      </div>

      <div className="rt-dos">
        <div className="tarjeta">
          <h3>En {p.entidad.nombre}</h3>
          <p className="sub" style={{ marginTop: 0, fontSize: 12.5 }}>{p.periodo}.</p>
          {p.suficiente ? (
            <>
              <FilaLugar titulo="Tus prácticas del mes" valor={`${p.yo.practicas_mes}`} lugar={p.en_mi_entidad.practicas} unidad="practicas" />
              <FilaLugar titulo="Tu dominio promedio" valor={dom0(p.yo.dominio)} lugar={p.en_mi_entidad.dominio} unidad="dominio" />
              <FilaLugar titulo="Tu racha" valor={`${p.yo.racha} día${p.yo.racha === 1 ? "" : "s"}`} lugar={p.en_mi_entidad.racha} unidad="dias" />
              <p className="sub" style={{ fontSize: 12.5, marginBottom: 0 }}>Comparas con {(p.en_mi_entidad.practicas?.de ?? 1) - 1} compañeros de tu entidad. Tu puesto exacto solo aparece cuando vas en la mitad de arriba.</p>
            </>
          ) : <p className="sub">Tu equipo tiene menos de {p.min_grupo} personas en la app: todavía no se compara.</p>}
        </div>

        <div className="tarjeta">
          <h3>{p.entidad.nombre} frente al Distrito</h3>
          <p className="sub" style={{ marginTop: 0, fontSize: 12.5 }}>Promedios de {ent.personas ?? "—"} personas de tu entidad y {p.distrito.personas} del Distrito en la app.</p>
          <Comparar titulo="Prácticas por persona (mes)" a={ent.practicas_por_persona ?? null} b={p.distrito.practicas_por_persona}
            max={maxPp} fmt={(v) => (v == null ? "—" : v.toLocaleString("es-CO"))} nombreA={p.entidad.nombre} />
          <Comparar titulo="Dominio promedio" a={ent.dominio ?? null} b={p.distrito.dominio} max={1} fmt={dom0} nombreA={p.entidad.nombre} />
          <Comparar titulo="Personas certificadas" a={ent.certificados_pct ?? null} b={p.distrito.certificados_pct} max={100} fmt={pct0} nombreA={p.entidad.nombre} />
        </div>
      </div>

      <div className="tarjeta">
        <h3>Entidades en la app · prácticas por persona</h3>
        {p.entidades.map((e) => (
          <div key={e.id} className={`rt-ranking ${e.es_mia ? "mia" : ""}`}>
            <span className="rt-puesto">{e.puesto_practica}</span>
            <MiniBarra etiqueta={e.nombre} valor={e.practicas_por_persona ?? 0} max={maxPp} clase={e.es_mia ? "rojo" : "negro"} />
          </div>
        ))}
        <p className="sub" style={{ fontSize: 12.5, marginBottom: 0 }}>Resaltada, la tuya. Hoy están las dos entidades piloto; cada entidad que entra a la app aparece aquí.</p>
      </div>

      {p.tablero.listos != null && (
        <div className="tarjeta amarilla">
          <span className="etiqueta">Dato real</span>
          <p style={{ margin: "10px 0 4px", fontSize: 17 }}><b>{p.entidad.nombre}: {p.tablero.listos} servidores listos para certificarse</b>, puesto {p.tablero.puesto} entre {p.tablero.de} entidades.</p>
          <p style={{ fontSize: 12.5, margin: 0 }}>{p.tablero.fuente}</p>
        </div>
      )}
      <p className="sub" style={{ fontSize: 12 }}>Personas y actividad de ejemplo. Nadie ve tu nombre en esta comparación.</p>
    </div>
  );
}

// ============================================================ sesiones del cuidador: código, reservas y agenda
function Sesiones({ ir, codigoQR, alCambiar }: { ir: Ir; codigoQR?: string; alCambiar: () => void }) {
  const [agenda, setAgenda] = useState<Agenda | null>(null);
  const [error, setError] = useState("");
  const [codigo, setCodigo] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [res, setRes] = useState<ResultadoAsistencia | null>(null);
  const [fallo, setFallo] = useState("");
  const [aviso, setAviso] = useState("");
  const [ocupado, setOcupado] = useState<number | null>(null);
  const [encuesta, setEncuesta] = useState<EstadoEncuesta | null>(null);
  const yaQR = useRef(false);

  const cargar = () => retoApi.sesiones().then(setAgenda).catch((e) => setError(e.message));
  useEffect(() => { cargar(); }, []);

  const enviar = (cod: string, metodo: "codigo" | "qr") => {
    setEnviando(true); setFallo(""); setRes(null);
    retoApi.asistir(cod, metodo)
      .then((r) => {
        setRes(r); setCodigo(""); alCambiar(); cargar();
        if (metodo === "qr") window.history.replaceState(null, "", "#/sesiones");   // recargar no vuelve a registrar
        if (r.encuesta.pedir === "despues") setTimeout(() => setEncuesta(r.encuesta), 1600);
      })
      .catch((e) => setFallo(e.message))
      .finally(() => setEnviando(false));
  };
  useEffect(() => {
    if (codigoQR && !yaQR.current) { yaQR.current = true; setCodigo(codigoQR); enviar(codigoQR, "qr"); }
  }, [codigoQR]); // eslint-disable-line react-hooks/exhaustive-deps

  const alEnviar = (e: FormEvent) => { e.preventDefault(); if (codigo.replace(/\W/g, "").length >= 6) enviar(codigo, "codigo"); };
  const reservar = (s: SesionAg, cancelar: boolean) => {
    setOcupado(s.id); setAviso("");
    (cancelar ? retoApi.cancelar(s.id) : retoApi.reservar(s.id))
      .then((r) => { setAviso(r.mensaje); cargar(); window.setTimeout(() => setAviso(""), 4000); })
      .catch((e) => setAviso(e.message))
      .finally(() => setOcupado(null));
  };

  if (error) return <Falla msg={error} />;
  if (!agenda) return <Cargando />;
  const c = agenda.certificacion;
  const grupos = agenda.sesiones.reduce<Record<string, SesionAg[]>>((acc, s) => { (acc[s.fecha] ??= []).push(s); return acc; }, {});

  return (
    <div className="rt-sesiones">
      {encuesta && <Encuesta estado={encuesta} alCerrar={() => setEncuesta(null)} />}
      <Volver onClick={() => ir("inicio")} />
      <p className="titulo-grande">Sesiones y asistencia</p>
      <p className="sub" style={{ marginTop: 0 }}>Tu asistencia queda con un código: sin Forms y sin listas de papel.</p>

      {res ? (
        <div className={`tarjeta ${res.recien_certificado ? "rt-certificado" : "rt-ok"}`}>
          {res.recien_certificado && <div className="rt-confeti" aria-hidden>{Array.from({ length: 14 }, (_, i) => <i key={i} />)}</div>}
          <div className="rt-check" aria-hidden>✓</div>
          <h2 style={{ textAlign: "center", margin: "8px 0 4px" }}>{res.recien_certificado ? "¡Te certificaste!" : "¡Asistencia registrada!"}</h2>
          <p style={{ textAlign: "center" }}>{res.mensaje}</p>
          <p className="sub" style={{ textAlign: "center", fontSize: 13 }}>{res.sesion.titulo}</p>
          <div className="rt-puntos">{Array.from({ length: res.certificacion.requeridas }, (_, i) => <i key={i} className={i < res.certificacion.sesiones_vigencia ? "lleno" : ""} />)}</div>
          <button className="btn claro chico" style={{ display: "block", margin: "10px auto 0" }} onClick={() => setRes(null)}>Registrar otro código</button>
        </div>
      ) : (
        <form className="tarjeta negra rt-codigo" onSubmit={alEnviar}>
          <label htmlFor="rt-cod"><b>¿Estás en una sesión?</b><br /><span style={{ opacity: .85, fontSize: 14 }}>Escribe el código que está en la pantalla o escanea el QR con la cámara del celular.</span></label>
          <input id="rt-cod" className="rt-input" value={codigo} maxLength={8} autoComplete="off" autoCapitalize="characters" spellCheck={false}
            placeholder="ABC 123" inputMode="text" onChange={(e) => setCodigo(e.target.value.toUpperCase())} aria-describedby="rt-cod-ayuda" />
          <button className="btn amarillo ancho" disabled={enviando || codigo.replace(/\W/g, "").length < 6}>{enviando ? "Registrando…" : "Registrar asistencia"}</button>
          {fallo && <p className="rt-fallo" role="alert">{fallo}</p>}
          <p id="rt-cod-ayuda" style={{ fontSize: 12.5, opacity: .75, margin: "8px 0 0" }}>Son 6 letras y números. No importan los espacios ni las mayúsculas.</p>
        </form>
      )}

      <div className="tarjeta">
        <div className="fila entre"><h3 style={{ margin: 0 }}>Tu certificación</h3>{c.certificado ? <span className="etiqueta verde">Certificado</span> : <span className="etiqueta clara">Te falta{c.faltan > 1 ? "n" : ""} {c.faltan}</span>}</div>
        <div className="rt-puntos izq">{Array.from({ length: c.requeridas }, (_, i) => <i key={i} className={i < c.sesiones_vigencia ? "lleno" : ""} />)}<span className="sub">{c.sesiones_vigencia} de {c.requeridas} sesiones este año</span></div>
      </div>

      <h3 className="rt-h">Próximas sesiones</h3>
      {aviso && <div className="rt-toast" role="status">{aviso}</div>}
      {Object.entries(grupos).map(([fecha, ss]) => (
        <section key={fecha}>
          <p className="rt-dia">{fechaLarga(fecha, agenda.hoy)}</p>
          {ss.map((s) => <ItemSesion key={s.id} s={s} ocupado={ocupado === s.id} reservar={reservar} />)}
        </section>
      ))}
      <p className="sub" style={{ fontSize: 12 }}>Sesiones y lugares de ejemplo. {agenda.nota}</p>
    </div>
  );
}

function ItemSesion({ s, ocupado, reservar }: { s: SesionAg; ocupado: boolean; reservar: (s: SesionAg, cancelar: boolean) => void }) {
  const lleno = s.quedan === 0 && !s.mi_reserva;
  return (
    <div className={`rt-item ${s.modalidad}`}>
      <div className="fila entre" style={{ alignItems: "flex-start" }}>
        <span className={`rt-modo ${s.modalidad}`}>{MODALIDAD[s.modalidad]}</span>
        {s.asisti ? <span className="rt-chip verde">Asististe ✓</span> : s.registro_abierto ? <span className="rt-chip rojo">Registro abierto</span> : null}
      </div>
      <b className="rt-item-titulo">{s.titulo}</b>
      <span className="sub rt-item-meta">{[s.hora, s.lugar].filter(Boolean).join(" · ")}</span>
      {s.modalidad === "presencial" && s.cupo ? (
        <div className="rt-cupo">
          <div className="rt-cupo-barra"><b style={{ width: `${Math.min(100, (s.reservados / s.cupo) * 100)}%` }} className={s.quedan != null && s.quedan <= 3 ? "pocos" : ""} /></div>
          <div className="fila entre" style={{ flexWrap: "wrap", gap: 8 }}>
            <span className="sub" style={{ fontSize: 13 }}>{s.mi_reserva ? <b className="ok">Tienes tu cupo</b> : lleno ? "Cupo lleno" : `Quedan ${s.quedan} de ${s.cupo} cupos`}</span>
            {!s.asisti && (s.mi_reserva
              ? <button className="btn claro chico" disabled={ocupado} onClick={() => reservar(s, true)}>Liberar mi cupo</button>
              : <button className="btn chico" disabled={ocupado || lleno} onClick={() => reservar(s, false)}>{lleno ? "Sin cupo" : "Reservar cupo"}</button>)}
          </div>
        </div>
      ) : (
        <span className="sub rt-sin-reserva">{s.modalidad === "curso" ? "El avance se registra en el Aula del Saber." : "No necesitas reservar: ese día entras por el enlace y registras tu asistencia con el código."}</span>
      )}
    </div>
  );
}

// ============================================================ quien dirige: la sesión del día (tarjeta del panel)
export function SesionDelDia({ ir, enAgenda = false }: { ir: Ir; enAgenda?: boolean }) {
  const [g, setG] = useState<Gestion | null>(null);
  const [error, setError] = useState("");
  const [ocupado, setOcupado] = useState<number | null>(null);
  const cargar = () => retoApi.gestion().then(setG).catch((e) => setError(e.message));
  useEffect(() => { cargar(); }, []);
  if (error) return <Falla msg={error} />;
  if (!g) return null;
  const abrir = (id: number) => { setOcupado(id); retoApi.abrir(id).then(() => ir(`sesion/${id}`)).catch((e) => setError(e.message)).finally(() => setOcupado(null)); };
  return (
    <div className="tarjeta rt-del-dia">
      <div className="fila entre" style={{ flexWrap: "wrap", gap: 8 }}>
        <div>
          <span className="etiqueta roja">Asistencia sin Forms</span>
          <h3 style={{ margin: "8px 0 2px" }}>Sesión del día</h3>
          <p className="sub" style={{ margin: 0, fontSize: 13 }}>Abres el registro, proyectas el código o el QR y cada persona marca su asistencia desde el celular.</p>
        </div>
        {!enAgenda && <button className="btn negro chico" onClick={() => ir("sesiones")}>Agenda y nueva sesión</button>}
      </div>
      {g.hoy.length === 0 && <p className="sub">Hoy no tienes sesiones. Crea una en «Agenda y nueva sesión».</p>}
      {g.hoy.map((s) => (
        <div key={s.id} className="rt-hoy">
          <div style={{ flex: 1, minWidth: 0 }}>
            <b>{s.titulo}</b>
            <div className="sub" style={{ fontSize: 13 }}>{s.hora} · {MODALIDAD[s.modalidad]}{s.cupo ? ` · ${s.reservados} reservas de ${s.cupo}` : ""} · <b>{s.registrados}</b> registrados</div>
          </div>
          {s.abierta && s.codigo ? (
            <button className="rt-codigo-chico" onClick={() => ir(`sesion/${s.id}`)} title="Proyectar código y QR">
              <small>Código</small>{formatoCodigo(s.codigo)}<small>Proyectar →</small>
            </button>
          ) : (
            <button className="btn chico" disabled={ocupado === s.id} onClick={() => abrir(s.id)}>{ocupado === s.id ? "Abriendo…" : "Abrir registro"}</button>
          )}
        </div>
      ))}
    </div>
  );
}

// ============================================================ quien dirige: agenda y nueva sesión
function Organizador({ ir, yo }: { ir: Ir; yo: Yo }) {
  const [g, setG] = useState<Gestion | null>(null);
  const [error, setError] = useState("");
  const [titulo, setTitulo] = useState("");
  const [modalidad, setModalidad] = useState("presencial");
  const [habilidad, setHabilidad] = useState("socioemocional");
  const [cupo, setCupo] = useState("30");
  const [lugar, setLugar] = useState("");
  const [creando, setCreando] = useState(false);
  useEffect(() => { retoApi.gestion().then(setG).catch((e) => setError(e.message)); }, []);
  const crear = (e: FormEvent) => {
    e.preventDefault(); setCreando(true);
    retoApi.crear({ titulo, modalidad, habilidad, lugar, cupo: modalidad === "presencial" && cupo ? Number(cupo) : null })
      .then((s) => ir(`sesion/${s.id}`)).catch((er) => setError(er.message)).finally(() => setCreando(false));
  };
  const volver = yo.rol === "secretaria" ? "distrito" : "entidad";
  return (
    <div className="rt-organizador">
      <Volver onClick={() => ir(volver)}>← Volver al panel</Volver>
      <p className="titulo-grande">Sesiones y asistencia</p>
      <p className="sub" style={{ marginTop: 0 }}>{yo.rol === "secretaria" ? "Secretaría General: abres el registro de cualquier sesión del Distrito." : `Enlace de ${yo.entidad?.nombre ?? "tu entidad"}: tu entidad organiza y registra sin Forms.`}</p>
      {error && <Falla msg={error} />}
      <div className="rt-dos">
        <SesionDelDia ir={ir} enAgenda />
        <form className="tarjeta" onSubmit={crear}>
          <span className="etiqueta">Autogestión</span>
          <h3 style={{ margin: "8px 0 4px" }}>Crear una sesión de hoy</h3>
          <p className="sub" style={{ marginTop: 0, fontSize: 13 }}>Por ejemplo: «El lunes al parque con los gestores». Se abre con su código al instante.</p>
          <label className="rt-campo">Nombre de la sesión<input value={titulo} onChange={(e) => setTitulo(e.target.value)} required minLength={5} placeholder="Ej.: Repaso de lenguaje claro con el equipo de ventanilla" /></label>
          <div className="rt-campos">
            <label className="rt-campo">Modalidad<select value={modalidad} onChange={(e) => setModalidad(e.target.value)}><option value="presencial">Presencial</option><option value="en_vivo">En vivo (virtual)</option></select></label>
            <label className="rt-campo">Habilidad<select value={habilidad} onChange={(e) => setHabilidad(e.target.value)}><option value="tecnica">Técnica</option><option value="socioemocional">Socioemocional</option><option value="estrategica">Estratégica</option></select></label>
            {modalidad === "presencial" && <label className="rt-campo">Cupo<input type="number" min={1} max={2000} value={cupo} onChange={(e) => setCupo(e.target.value)} /></label>}
          </div>
          <label className="rt-campo">Lugar o enlace<input value={lugar} onChange={(e) => setLugar(e.target.value)} placeholder="Ej.: Parque de la localidad · punto de encuentro" /></label>
          <button className="btn ancho" disabled={creando || titulo.trim().length < 5}>{creando ? "Creando…" : "Crear y abrir el registro"}</button>
        </form>
      </div>
      {g && g.proximas.length > 0 && (
        <div className="tarjeta">
          <h3>Próximas sesiones que diriges</h3>
          {g.proximas.map((s) => (
            <div key={s.id} className="rt-fila-prox">
              <div><b>{s.titulo}</b><div className="sub" style={{ fontSize: 13 }}>{fechaLarga(s.fecha, hoyISO())} · {s.hora} · {MODALIDAD[s.modalidad]}</div></div>
              <span className="sub" style={{ fontSize: 13, whiteSpace: "nowrap" }}>{s.cupo ? `${s.reservados}/${s.cupo} reservas` : "Sin reserva"}</span>
            </div>
          ))}
          <p className="sub" style={{ fontSize: 12.5, marginBottom: 0 }}>El código se abre el mismo día de la sesión.</p>
        </div>
      )}
    </div>
  );
}

// ============================================================ quien dirige: pantalla para proyectar (código + QR + asistentes)
function QR({ texto }: { texto: string }) {
  const { lado, d } = useMemo(() => rutaQR(matrizQR(texto)), [texto]);
  return (
    <svg className="rt-qr" viewBox={`0 0 ${lado} ${lado}`} role="img" aria-label="Código QR para registrar la asistencia" shapeRendering="crispEdges">
      <rect width={lado} height={lado} fill="#fff" />
      <path d={d} fill="#202729" />
    </svg>
  );
}

function PantallaSesion({ id, ir, yo }: { id: number; ir: Ir; yo: Yo }) {
  const [s, setS] = useState<PanelSesion | null>(null);
  const [error, setError] = useState("");
  const [ocupado, setOcupado] = useState(false);
  useEffect(() => {
    let vivo = true;
    const leer = () => retoApi.panel(id).then((x) => vivo && setS(x)).catch((e) => vivo && setError(e.message));
    leer();
    const t = window.setInterval(leer, 4000);   // se actualiza solo mientras la gente registra
    return () => { vivo = false; window.clearInterval(t); };
  }, [id]);
  if (error) return <Falla msg={error} />;
  if (!s) return <Cargando />;
  const accion = (abrir: boolean) => { setOcupado(true); (abrir ? retoApi.abrir(id) : retoApi.cerrar(id)).then(setS).catch((e) => setError(e.message)).finally(() => setOcupado(false)); };
  return (
    <div className="rt-pantalla">
      <Volver onClick={() => ir(yo.rol === "secretaria" ? "distrito" : "entidad")}>← Volver al panel</Volver>
      <div className="rt-proyectar">
        <div className="rt-proy-info">
          <span className={`rt-modo ${s.modalidad}`}>{MODALIDAD[s.modalidad]}</span>
          <h1 className="rt-proy-titulo">{s.titulo}</h1>
          <p className="sub" style={{ margin: 0 }}>{[s.hora, s.lugar].filter(Boolean).join(" · ")}</p>
          {s.abierta && s.codigo ? (
            <>
              <p className="rt-instruccion">Abre <b>Cuidadores</b> en tu celular, toca <b>«Tengo un código»</b> y escribe:</p>
              <div className="rt-codigo-grande" aria-label={`Código ${s.codigo.split("").join(" ")}`}>{formatoCodigo(s.codigo)}</div>
              <p className="sub" style={{ margin: "6px 0 0" }}>O escanea el QR con la cámara.</p>
            </>
          ) : (
            <div className="aviso" style={{ marginTop: 14 }}><b>El registro está cerrado.</b> {s.registrados} personas registradas. Puedes reabrirlo si alguien llegó tarde.</div>
          )}
        </div>
        {s.abierta && s.codigo && <div className="rt-proy-qr"><QR texto={urlAsistencia(s.codigo)} /></div>}
      </div>

      <div className="rt-dos">
        <div className="tarjeta rt-contador">
          <div className="fila entre"><h3 style={{ margin: 0 }}>Asistencia en vivo</h3><span className="rt-punto-vivo" aria-hidden />{" "}</div>
          <div className="rt-cifras">
            <div><span className="cifra verde">{s.registrados}</span><span className="sub">registrados</span></div>
            {s.cupo != null && <div><span className="cifra">{s.reservados}</span><span className="sub">reservas de {s.cupo}</span></div>}
            {s.reservaron_sin_registro > 0 && <div><span className="cifra roja">{s.reservaron_sin_registro}</span><span className="sub">reservaron y aún no registran</span></div>}
          </div>
          {Object.keys(s.por_entidad).length > 0 && (
            <div className="rt-entidades">{Object.entries(s.por_entidad).map(([e, n]) => <span key={e} className="rt-chip gris">{e}: {n}</span>)}</div>
          )}
          <div className="fila" style={{ gap: 8, marginTop: 12, flexWrap: "wrap" }}>
            {s.abierta ? <button className="btn negro chico" disabled={ocupado} onClick={() => accion(false)}>Cerrar el registro</button>
              : s.es_hoy && <button className="btn chico" disabled={ocupado} onClick={() => accion(true)}>Reabrir el registro</button>}
          </div>
          <p className="sub" style={{ fontSize: 12.5, marginBottom: 0 }}>Cada registro suma a la certificación de la persona (3 sesiones al año) y a las fichas CC-02 y CC-06. Reemplaza el Forms de asistencia.</p>
        </div>
        <div className="tarjeta">
          <h3>{yo.rol === "enlace" ? "Tu gente que ya registró" : "Registros por entidad"}</h3>
          {s.personas.length > 0 ? (
            <ul className="rt-lista">
              {s.personas.map((p, i) => (
                <li key={i}><span className="rt-av" aria-hidden>{p.nombre.charAt(0)}</span><span style={{ flex: 1 }}>{p.nombre}{p.reservo && <small className="sub"> · había reservado</small>}</span><span className="sub" style={{ fontSize: 12.5 }}>{p.hora}{p.metodo === "qr" ? " · QR" : ""}</span></li>
              ))}
            </ul>
          ) : <p className="sub">{yo.rol === "enlace" ? "Todavía nadie de tu entidad. Apenas alguien escriba el código, aparece aquí." : "Aquí ves conteos por entidad."}</p>}
          {s.otras_entidades ? <p className="sub" style={{ fontSize: 13 }}>Y {s.otras_entidades} de otras entidades.</p> : null}
          <p className="sub" style={{ fontSize: 12, marginBottom: 0 }}>{s.privacidad}</p>
        </div>
      </div>
    </div>
  );
}
