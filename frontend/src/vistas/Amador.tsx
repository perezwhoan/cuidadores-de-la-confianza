// Amador, el embajador: el chat para situaciones difíciles de la atención (#/amador).
// Responde con el protocolo del Manual v3 que aplica, lo cita con enlace a su guía y dice quién respondió.
// La conversación no se guarda en el servidor: vive en esta pantalla.
import { useEffect, useRef, useState } from "react";
import { getAvatar, type AvatarData } from "../api_bienestar";
import { getAmador, hablarConAmador, type AmadorInicio, type BloqueCroma, type MensajeAmador, type RespuestaAmador } from "../api_amador";
import { Cargando, Falla, Progreso, Volver } from "../componentes";
import { AmadorSVG, AvatarSVG, textoHaciaAmador } from "./Avatar";
import "../estilos_amador.css";

export const RUTA_AMADOR = "amador";

/** Botón listo para el inicio (lo pone la sesión principal): Amador en miniatura y su nombre. */
export function AmadorBoton({ ir }: { ir: (r: string) => void }) {
  return (
    <button className="acceso am-boton" onClick={() => ir(RUTA_AMADOR)}>
      <span className="am-boton-fig" aria-hidden="true"><AmadorSVG tam={52} animado={false} /></span>
      <b>Amador</b>
      <span>El embajador te ayuda en una situación difícil</span>
    </button>
  );
}

type Turno = { quien: "yo"; texto: string } | { quien: "amador"; r: RespuestaAmador };

/** «Verificar con Croma»: la norma que mencionó el ciudadano y quién la verificó. Sin la fuente oficial no se afirma nada. */
function TarjetaCroma({ c }: { c: BloqueCroma }) {
  const ok = c.estado === "verificado";
  return (
    <div className={`am-croma ${ok ? "ok" : "pend"}`}>
      <div className="am-croma-cab">
        <span className="am-croma-et">{ok ? "Verificado con Croma" : "Verificar con Croma"}</span>
        <span className="am-croma-quien">{c.quien}</span>
      </div>
      {ok ? (
        <ul className="am-croma-lista">
          {c.verificaciones.map((v, i) => (
            <li key={i}>
              <b>{v.norma}</b>
              {v.encontrada ? (<>
                <span>{v.que_dice}</span>
                <span className="am-croma-fuente">Fuente oficial: {v.fuente}{v.enlace && <> · <a href={v.enlace} target="_blank" rel="noreferrer">ver la norma</a></>}</span>
              </>) : <span className="am-croma-fuente">No se encontró en la fuente oficial: por verificar.</span>}
            </li>
          ))}
        </ul>
      ) : (<>
        <p className="am-croma-txt">El ciudadano mencionó:</p>
        <ul className="am-croma-lista">
          {c.normas.map((n) => (
            <li key={n.clave}>
              <b>{n.nombre}</b>
              {n.titulo_oficial && <span className="am-croma-titulo">Título oficial: «{n.titulo_oficial}»</span>}
              {n.nota && <span className="am-croma-nota">{n.nota}</span>}
              <span className="am-croma-fuente">Dónde verificarla: {n.fuente_sugerida}</span>
            </li>
          ))}
        </ul>
        <p className="am-croma-txt">{c.aviso} No le confirmes ni le niegues lo que dice hasta verificarla.</p>
      </>)}
      <h4>Qué decirle {ok ? "sobre la norma" : "mientras tanto"}</h4>
      <p className="am-decir">{c.que_decir}</p>
    </div>
  );
}

function TarjetaRespuesta({ r, ir }: { r: RespuestaAmador; ir: (x: string) => void }) {
  return (
    <div className="am-resp">
      {r.emergencia_123 && (
        <div className="am-123" role="alert">
          <b>¿Hay riesgo para la vida? Llama ya al 123.</b>
          <span>Línea de emergencias de Bogotá · <a href="tel:123">123</a></span>
        </div>
      )}
      <p className="am-resp-txt">{r.respuesta}</p>
      {r.croma && <TarjetaCroma c={r.croma} />}
      <h4>Qué hacer ya</h4>
      <ol className="am-pasos">{r.pasos.map((p, i) => <li key={i}>{p}</li>)}</ol>
      <h4>Qué decir</h4>
      <p className="am-decir">{r.que_decir}</p>
      {r.evitar.length > 0 && (<><h4>Evita</h4><ul className="am-evitar">{r.evitar.map((p, i) => <li key={i}>{p}</li>)}</ul></>)}
      <h4>A dónde remitir</h4>
      <p className="am-remitir">{r.remitir}</p>
      {r.ofrecer_respira && (
        <button className="am-respira" onClick={() => ir("respira")}>
          <span className="am-respira-punto" aria-hidden="true" />
          <span><b>Tómate un minuto con Respira</b><br /><span>Si esto te está afectando a ti, también es parte del protocolo.</span></span>
        </button>
      )}
      <a className="am-cita" href={r.protocolo.guia}>
        <span className="am-cita-et">Manual v3</span>
        <span><b>{r.protocolo.nombre}</b><br /><span>{r.protocolo.fuente} · Ver la guía →</span></span>
      </a>
      <p className={`am-quien ${r.proveedor}`}>Respondió: {r.quien_respondio}</p>
      {r.croma && <p className={`am-quien ${r.croma.estado === "verificado" ? "claude" : ""}`}>Norma: {r.croma.quien}</p>}
    </div>
  );
}

export function Amador({ ir }: { ir: (r: string) => void }) {
  const [ini, setIni] = useState<AmadorInicio | null>(null);
  const [av, setAv] = useState<AvatarData | null>(null);
  const [error, setError] = useState("");
  const [turnos, setTurnos] = useState<Turno[]>([]);
  const [texto, setTexto] = useState("");
  const [pensando, setPensando] = useState(false);
  const [fallo, setFallo] = useState("");
  const fin = useRef<HTMLDivElement>(null);

  useEffect(() => {
    getAmador().then(setIni).catch((e) => setError(e.message));
    getAvatar().then(setAv).catch(() => null);      // si falla, Amador funciona igual
  }, []);
  useEffect(() => { if (turnos.length) fin.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [turnos, pensando]);

  if (error) return <Falla msg={error} />;
  if (!ini) return <Cargando />;

  const ultimoCaso = [...turnos].reverse().find((t): t is { quien: "amador"; r: RespuestaAmador } => t.quien === "amador")?.r.protocolo.caso_id ?? null;
  const ultimoProveedor = [...turnos].reverse().find((t): t is { quien: "amador"; r: RespuestaAmador } => t.quien === "amador")?.r.proveedor ?? ini.proveedor;

  const enviar = async (msg: string) => {
    const t = msg.trim();
    if (t.length < 3 || pensando) return;
    const nuevos: Turno[] = [...turnos, { quien: "yo", texto: t }];
    setTurnos(nuevos); setTexto(""); setFallo(""); setPensando(true);
    const historial: MensajeAmador[] = nuevos.map((x) => x.quien === "yo" ? { quien: "yo", texto: x.texto } : { quien: "amador", texto: x.r.respuesta });
    try {
      const r = await hablarConAmador(historial, ultimoCaso);
      setTurnos([...nuevos, { quien: "amador", r }]);
    } catch (e) { setFallo((e as Error).message); }
    setPensando(false);
  };

  return (
    <div className="am">
      <Volver onClick={() => ir("inicio")} />
      <div className="am-cabeza">
        <div className="am-fig"><AmadorSVG tam={104} /></div>
        <div>
          <span className="etiqueta roja">Amador, el embajador</span>
          <div className="am-globo">{ini.saludo}</div>
        </div>
      </div>
      <p className={`am-modo ${ultimoProveedor}`}>
        {ultimoProveedor === "claude" ? "Responde con IA (Claude) y el Manual v3" : "Sin IA: responde el motor local con la tarjeta del protocolo del Manual v3"}
      </p>

      {turnos.length === 0 && (
        <div className="am-sugeridas" aria-label="Preguntas para empezar">
          {ini.sugeridas.map((s) => <button key={s} className="am-chip" onClick={() => enviar(s)}>{s}</button>)}
        </div>
      )}

      <div className="am-chat" aria-live="polite">
        {turnos.map((t, i) => t.quien === "yo"
          ? <div key={i} className="am-yo">{t.texto}</div>
          : <div key={i} className="am-el"><span className="am-el-fig" aria-hidden="true"><AmadorSVG tam={34} animado={false} /></span><TarjetaRespuesta r={t.r} ir={ir} /></div>)}
        {pensando && <div className="am-el"><span className="am-el-fig" aria-hidden="true"><AmadorSVG tam={34} animado={false} /></span><div className="am-resp am-pensando">Amador está buscando el protocolo<span>.</span><span>.</span><span>.</span></div></div>}
        <div ref={fin} />
      </div>

      {fallo && <Falla msg={fallo} />}
      <form className="am-form" onSubmit={(e) => { e.preventDefault(); enviar(texto); }}>
        <label htmlFor="am-texto" className="am-oculto">Cuéntale a Amador qué está pasando</label>
        <textarea id="am-texto" rows={2} maxLength={1000} value={texto} placeholder="Cuéntale qué está pasando…"
          onChange={(e) => setTexto(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); enviar(texto); } }} />
        <button className="btn" type="submit" disabled={pensando || texto.trim().length < 3}>Enviar</button>
      </form>
      {turnos.length > 0 && <button className="btn claro chico am-nueva" onClick={() => { setTurnos([]); setFallo(""); }}>Nueva consulta</button>}
      <p className="am-privado">{ini.privacidad} No escribas nombres ni documentos de la persona que atiendes.</p>

      {av && (
        <button className="tarjeta am-tu" onClick={() => ir("avatar")}>
          <span className="am-tu-fig" aria-hidden="true"><AvatarSVG color={av.colores[av.color]} accesorios={av.accesorios} tam={56} animado={false} /></span>
          <span className="am-tu-txt">
            <b>{textoHaciaAmador(av.desbloqueados, av.total)}</b>
            <span>Cada accesorio que ganas practicando te acerca a ser Amador.</span>
            <Progreso valor={(av.desbloqueados / av.total) * 100} color="amarillo" />
          </span>
        </button>
      )}
      <p className="sub am-aviso">{ini.aviso}</p>
    </div>
  );
}
