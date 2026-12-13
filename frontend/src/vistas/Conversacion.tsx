import { useEffect, useRef, useState } from "react";
import { enviarTurno, iniciarConversacion, terminarConversacion, type Conversacion as Conv, type ResultadoConversacion, type TurnoChat } from "../api_ia";
import { Cargando, Falla, Volver } from "../componentes";
import "../estilos_ia.css";

// 0 muy alterada … 4 tranquila
const COLOR_ANIMO = ["var(--rojo)", "#f7a832", "var(--amarillo)", "#5fd3a4", "var(--verde)"];

function Persona({ animo }: { animo: number }) {
  return (
    <span className="ia-avatar" style={{ background: COLOR_ANIMO[animo] ?? "var(--amarillo)" }} aria-hidden>
      <svg viewBox="0 0 24 24" width="18" height="18"><circle cx="12" cy="8" r="4" fill="#202729" /><path d="M4 21c1.2-4.2 4.4-6.5 8-6.5s6.8 2.3 8 6.5" fill="#202729" /></svg>
    </span>
  );
}

export function Termometro({ animo, nombres }: { animo: number; nombres: string[] }) {
  return (
    <div className="ia-termometro" role="meter" aria-valuemin={0} aria-valuemax={4} aria-valuenow={animo} aria-label={`Cómo está la persona: ${nombres[animo]}`}>
      <div className="ia-termometro-barras">
        {nombres.map((_, i) => <span key={i} className={i <= animo ? "llena" : ""} style={i <= animo ? { background: COLOR_ANIMO[animo] } : undefined} />)}
      </div>
      <span className="ia-termometro-txt">La persona está: <b>{nombres[animo]}</b></span>
    </div>
  );
}

function Burbuja({ t }: { t: TurnoChat }) {
  if (t.quien === "servidor") return <div className="ia-fila yo"><div className="ia-burbuja yo">{t.texto}</div></div>;
  return (
    <div className="ia-fila">
      <Persona animo={t.animo ?? 2} />
      <div>
        <div className="ia-burbuja">{t.texto}</div>
        {t.por_que && <div className="ia-nota"><b>Lo que notó</b> {t.por_que}</div>}
      </div>
    </div>
  );
}

export function Conversacion({ ir, habilidad, alTerminar }: { ir: (r: string) => void; habilidad?: string; alTerminar: () => void }) {
  const [c, setC] = useState<Conv | null>(null);
  const [texto, setTexto] = useState("");
  const [esperando, setEsperando] = useState(false);
  const [res, setRes] = useState<ResultadoConversacion | null>(null);
  const [error, setError] = useState("");
  const pedido = useRef(false);
  const fin = useRef<HTMLDivElement>(null);

  const nueva = () => {
    setC(null); setRes(null); setTexto(""); setError("");
    iniciarConversacion(habilidad).then(setC).catch((e) => setError(e.message));
  };
  useEffect(() => { if (!pedido.current) { pedido.current = true; nueva(); } }, []);   // una sola aunque React monte dos veces
  useEffect(() => { if (c && c.turnos.length > 1) fin.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [c?.turnos.length, esperando]);

  const responder = async () => {
    if (!c || texto.trim().length < 2) return;
    const mio = texto.trim();
    setEsperando(true); setError(""); setTexto("");
    setC({ ...c, turnos: [...c.turnos, { quien: "servidor", texto: mio }] });   // se ve de una vez
    try { setC(await enviarTurno(c.id, mio)); }
    catch (e) { setError((e as Error).message); setTexto(mio); setC(c); }
    setEsperando(false);
  };
  const calificar = async () => {
    if (!c) return;
    setEsperando(true); setError("");
    try { setRes(await terminarConversacion(c.id)); alTerminar(); window.scrollTo(0, 0); }
    catch (e) { setError((e as Error).message); }
    setEsperando(false);
  };

  if (error && !c) return <Falla msg={error} />;
  if (!c) return <Cargando texto="Preparando a la persona con un caso del Manual de Servicio…" />;
  if (res) return <ResultadoChat res={res} c={c} ir={ir} otra={nueva} />;

  const n = c.turno_servidor;
  return (
    <div className="ia-chat">
      <Volver onClick={() => ir("inicio")} />
      <div className="tarjeta escenario ia-caso">
        <div className="fila entre"><span className="etiqueta roja">{c.habilidad_nombre}</span><span className="sub" style={{ fontSize: 12 }}>Conversación · Manual v3</span></div>
        <h2>{c.escenario.titulo}</h2>
        <p>{c.escenario.situacion}</p>
      </div>

      <div className="ia-estado">
        <Termometro animo={c.animo} nombres={c.animos} />
        <span className="ia-turno">{c.puede_responder ? `Tu turno ${n + 1} de ${c.turnos_max}` : "Último turno"}</span>
      </div>

      <div className="ia-mensajes" aria-live="polite">
        {c.turnos.map((t, i) => <Burbuja key={i} t={t} />)}
        {esperando && (
          <div className="ia-fila"><Persona animo={c.animo} /><div className="ia-burbuja ia-escribe" aria-label="La persona está respondiendo"><i /><i /><i /></div></div>
        )}
        <div ref={fin} className="ia-fin" />
      </div>

      {error && <Falla msg={error} />}

      {c.puede_responder ? (
        <div className="ia-redactar">
          <textarea value={texto} onChange={(e) => setTexto(e.target.value)} rows={3} disabled={esperando}
            placeholder={n === 0 ? "¿Qué le dices? Escríbelo como se lo dirías…" : "Respóndele…"}
            onKeyDown={(e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) responder(); }} />
          <div className="ia-acciones">
            {c.puede_terminar && <button className="btn claro chico" disabled={esperando} onClick={calificar}>Terminar y calificar</button>}
            <button className="btn" disabled={esperando || texto.trim().length < 2} onClick={responder}>{esperando ? "…" : "Responder"}</button>
          </div>
        </div>
      ) : (
        <button className="btn ancho" style={{ marginTop: 12 }} disabled={esperando} onClick={calificar}>
          {esperando ? "Revisando toda la conversación con el protocolo…" : "Ver mi calificación"}
        </button>
      )}
      <p className="sub" style={{ fontSize: 12, textAlign: "center" }}>La persona es ficticia y reacciona a lo que le dices. No escribas datos reales de ciudadanos.</p>
    </div>
  );
}

function ResultadoChat({ res, c, ir, otra }: { res: ResultadoConversacion; c: Conv; ir: (r: string) => void; otra: () => void }) {
  const ok = res.evaluacion.criterios.filter((x) => x.cumple).length;
  const mejoro = res.animo_final - res.animo_inicial;
  return (
    <>
      <div className="tarjeta celebra">
        <span className="etiqueta verde">+{res.puntos_ganados} puntos</span>
        <div style={{ margin: "14px 0 6px" }}><span className={`cifra ${res.puntaje >= 0.8 ? "verde" : "roja"}`}>{Math.round(res.puntaje * 100)} %</span></div>
        <p className="sub">Cumpliste {ok} de {res.evaluacion.criterios.length} pautas del protocolo · racha de {res.racha} día{res.racha === 1 ? "" : "s"}</p>
        <div className="ia-viaje" aria-label={`La persona pasó de ${c.animos[res.animo_inicial]} a ${res.animo_final_nombre}`}>
          <span style={{ background: COLOR_ANIMO[res.animo_inicial] }}>{c.animos[res.animo_inicial]}</span>
          <b aria-hidden>→</b>
          <span style={{ background: COLOR_ANIMO[res.animo_final] }}>{res.animo_final_nombre}</span>
        </div>
        <p style={{ fontWeight: 800, margin: "8px 0 0" }}>{mejoro > 0 ? "¡La calmaste!" : mejoro < 0 ? "Se alteró más: repasa la escucha activa." : "Siguió igual: te faltó conectar."}</p>
        {res.nivel_sube && <div className="aviso" style={{ marginTop: 10 }}><b>¡Subiste de nivel!</b> {res.nivel_sube.habilidad}: <b>{res.nivel_sube.nivel_nombre}</b>.</div>}
        {res.insignias_nuevas.length > 0 && <div style={{ marginTop: 10 }}>{res.insignias_nuevas.map((i) => <span className="insignia" key={i.codigo}><i />{i.nombre}</span>)}</div>}
      </div>
      <div className="tarjeta">
        <h3>Lo que te dice tu entrenador</h3>
        <p>{res.evaluacion.retro}</p>
      </div>
      <div className="tarjeta">
        <h3>La rúbrica del protocolo</h3>
        <p className="sub" style={{ marginTop: 0 }}>{res.protocolo} · {res.fuente}</p>
        {res.evaluacion.criterios.map((x, i) => (
          <div className="criterio" key={i}>
            <span className={x.cumple ? "marca-ok" : "marca-no"}>{x.cumple ? "✓" : "!"}</span>
            <div><b style={{ fontSize: 14.5 }}>{x.criterio}</b><br /><span className="sub" style={{ fontSize: 13 }}>{x.comentario}</span></div>
          </div>
        ))}
        {res.evaluacion.errores_detectados.length > 0 && (
          <div className="aviso" style={{ marginTop: 10, background: "#ffe8ec" }}><b>Ojo con esto:</b> {res.evaluacion.errores_detectados.join(" · ")}</div>
        )}
      </div>
      <details className="tarjeta ia-releer">
        <summary>Releer la conversación</summary>
        <div className="ia-mensajes">{res.turnos.map((t, i) => <Burbuja key={i} t={t} />)}</div>
      </details>
      <div className="grilla">
        <button className="btn claro" onClick={() => ir(`guias/${c.caso_id}`)}>Ver la guía</button>
        <button className="btn" onClick={otra}>Otra conversación</button>
      </div>
      <div style={{ textAlign: "center", marginTop: 12 }}><Volver onClick={() => ir("inicio")}>Volver al inicio</Volver></div>
      <p className="sub" style={{ fontSize: 11.5, textAlign: "center" }}>Calificado por {res.proveedor === "claude" ? "IA (Claude) con la rúbrica oficial" : "el motor local con la rúbrica oficial"}. Misma escala que la práctica de una respuesta.</p>
    </>
  );
}
