import { useEffect, useRef, useState } from "react";
import { api, type PracticaNueva, type PreguntaRepaso, type Resultado } from "../api";
import { Cargando, Falla, Volver } from "../componentes";

export function Practica({ ir, habilidad, alTerminar }: { ir: (r: string) => void; habilidad?: string; alTerminar: () => void }) {
  const [p, setP] = useState<PracticaNueva | null>(null);
  const [texto, setTexto] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [res, setRes] = useState<Resultado | null>(null);
  const [error, setError] = useState("");
  const pedido = useRef(false);

  const nueva = () => {
    setP(null); setRes(null); setTexto(""); setError("");
    api<PracticaNueva>("/practica", { body: { habilidad: habilidad || null } }).then(setP).catch((e) => setError(e.message));
  };
  useEffect(() => { if (!pedido.current) { pedido.current = true; nueva(); } }, []);   // una sola práctica aunque React monte dos veces

  const enviar = async () => {
    if (!p) return;
    setEnviando(true); setError("");
    try {
      const r = await api<Resultado>(`/practica/${p.id}/respuesta`, { body: { texto } });
      setRes(r); alTerminar(); window.scrollTo(0, 0);
    } catch (e) { setError((e as Error).message); }
    setEnviando(false);
  };

  if (error && !p) return <Falla msg={error} />;
  if (!p) return <Cargando texto="Armando tu caso con el Manual de Servicio…" />;

  if (res) {
    const ok = res.evaluacion.criterios.filter((c) => c.cumple).length;
    return (
      <>
        <div className="tarjeta celebra">
          <span className="etiqueta verde">+{res.puntos_ganados} puntos</span>
          <div style={{ margin: "14px 0 6px" }}><span className={`cifra ${res.puntaje >= 0.8 ? "verde" : "roja"}`}>{Math.round(res.puntaje * 100)} %</span></div>
          <p className="sub">Cumpliste {ok} de {res.evaluacion.criterios.length} pautas del protocolo · racha de {res.racha} día{res.racha === 1 ? "" : "s"}</p>
          {res.nivel_sube && <div className="aviso" style={{ marginTop: 10 }}><b>¡Subiste de nivel!</b> {res.nivel_sube.habilidad}: <b>{res.nivel_sube.nivel_nombre}</b>. Ya no vas a repetir lo que dominas.</div>}
          {res.insignias_nuevas.length > 0 && <div style={{ marginTop: 10 }}>{res.insignias_nuevas.map((i) => <span className="insignia" key={i.codigo}><i />{i.nombre}</span>)}</div>}
        </div>
        <div className="tarjeta">
          <h3>Lo que te dice tu entrenador</h3>
          <p>{res.evaluacion.retro}</p>
        </div>
        <div className="tarjeta">
          <h3>La rúbrica del protocolo</h3>
          <p className="sub" style={{ marginTop: 0 }}>{res.protocolo} · {res.fuente}</p>
          {res.evaluacion.criterios.map((c, i) => (
            <div className="criterio" key={i}>
              <span className={c.cumple ? "marca-ok" : "marca-no"}>{c.cumple ? "✓" : "!"}</span>
              <div><b style={{ fontSize: 14.5 }}>{c.criterio}</b><br /><span className="sub" style={{ fontSize: 13 }}>{c.comentario}</span></div>
            </div>
          ))}
          {res.evaluacion.errores_detectados.length > 0 && (
            <div className="aviso" style={{ marginTop: 10, background: "#ffe8ec" }}><b>Ojo con esto:</b> {res.evaluacion.errores_detectados.join(" · ")}</div>
          )}
        </div>
        <div className="grilla">
          <button className="btn claro" onClick={() => ir(`guias/${p.caso_id}`)}>Ver la guía</button>
          <button className="btn" onClick={nueva}>Otro caso</button>
        </div>
        <div style={{ textAlign: "center", marginTop: 12 }}><Volver onClick={() => ir("inicio")}>Volver al inicio</Volver></div>
        <p className="sub" style={{ fontSize: 11.5, textAlign: "center" }}>Calificado por {res.proveedor === "claude" ? "IA (Claude) con la rúbrica oficial" : "el motor local con la rúbrica oficial"}.</p>
      </>
    );
  }

  return (
    <>
      <Volver onClick={() => ir("inicio")} />
      <div className="tarjeta escenario">
        <div className="fila entre"><span className="etiqueta roja">{p.habilidad_nombre}</span><span className="sub" style={{ fontSize: 12 }}>{p.protocolo.split(" ").slice(0, 1)} · Manual v3</span></div>
        <h2 style={{ marginTop: 10, fontSize: 21 }}>{p.escenario.titulo}</h2>
        <p>{p.escenario.situacion}</p>
        <p className="cita">{p.escenario.lo_que_dice}</p>
        <p style={{ fontWeight: 800 }}>{p.escenario.pregunta}</p>
      </div>
      <textarea value={texto} onChange={(e) => setTexto(e.target.value)} placeholder="Escribe o dicta lo que harías y dirías, paso a paso…" />
      {error && <Falla msg={error} />}
      <button className="btn ancho" style={{ marginTop: 12 }} disabled={enviando || texto.trim().length < 10} onClick={enviar}>
        {enviando ? "Revisando con el protocolo…" : "Enviar mi respuesta"}
      </button>
      <p className="sub" style={{ fontSize: 12, textAlign: "center" }}>Personas del caso: ficticias. No escribas datos reales de ciudadanos.</p>
    </>
  );
}

export function Repaso({ ir, alTerminar }: { ir: (r: string) => void; alTerminar: () => void }) {
  const [qs, setQs] = useState<PreguntaRepaso[] | null>(null);
  const [i, setI] = useState(0);
  const [elegida, setElegida] = useState<number | null>(null);
  const [fb, setFb] = useState<{ acierto: boolean; correcta: string } | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { api<PreguntaRepaso[]>("/repaso").then(setQs).catch((e) => setError(e.message)); }, []);

  if (error) return <Falla msg={error} />;
  if (!qs) return <Cargando />;
  if (!qs.length || i >= qs.length) {
    return (
      <div className="tarjeta celebra">
        <p className="titulo-grande">¡Al día!</p>
        <p className="sub">Repasar a las 2 semanas y a los 3 meses es lo que hace que lo aprendido se quede.</p>
        <button className="btn" onClick={() => { alTerminar(); ir("inicio"); }}>Volver al inicio</button>
      </div>
    );
  }
  const q = qs[i];
  const responder = async (k: number) => {
    if (fb) return;
    setElegida(k);
    const r = await api<{ acierto: boolean; correcta: string }>(`/repaso/${q.id}`, { body: { opcion: k } });
    setFb(r);
  };
  return (
    <>
      <Volver onClick={() => ir("inicio")} />
      <span className="etiqueta">{q.tipo === "14d" ? "Repaso · 2 semanas" : "Repaso · 3 meses"}</span>
      <p style={{ fontWeight: 800, fontSize: 18, lineHeight: 1.35 }}>{q.pregunta}</p>
      {q.opciones.map((o, k) => (
        <button key={k} className={`opcion ${fb ? (o === fb.correcta ? "correcta" : k === elegida ? "incorrecta" : "") : ""}`} onClick={() => responder(k)}>{o}</button>
      ))}
      {fb && (
        <>
          <div className="aviso" style={{ marginTop: 6 }}>{fb.acierto ? "¡Bien! Lo recuerdas." : "Casi. La correcta está marcada en verde."}</div>
          <button className="btn ancho" style={{ marginTop: 12 }} onClick={() => { setI(i + 1); setElegida(null); setFb(null); }}>Siguiente</button>
        </>
      )}
    </>
  );
}
