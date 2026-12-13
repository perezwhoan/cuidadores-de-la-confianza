import { useState } from "react";
import { pedirPlan, type PlanSesion } from "../api_ia";
import { Falla } from "../componentes";
import "../estilos_ia.css";

const EJEMPLOS = [
  "Gestores en territorio, poco tiempo, el lunes en el parque",
  "Equipo de la línea telefónica, una hora en la sala, llamadas de personas muy alteradas",
  "Punto presencial con filas largas, 45 minutos antes de abrir",
];
const MODALIDAD = { presencial: "Presencial", en_vivo: "Virtual en vivo", curso: "Curso" };

function comoTexto(p: PlanSesion): string {
  return [
    p.titulo, `Objetivo: ${p.objetivo}`, `${p.duracion_min} min · ${MODALIDAD[p.modalidad]} · ${p.lugar}`, "",
    ...p.actividades.map((a, i) => `${i + 1}. ${a.nombre} (${a.minutos} min)${a.protocolo ? ` · Protocolo ${a.protocolo}` : ""}\n   ${a.como}`), "",
    "Preparar:", ...p.preparar.map((x) => `- ${x}`), "", `Asistencia: ${p.asistencia}`,
    `Indicador: ${p.indicador.codigo} · ${p.indicador.nombre}. ${p.indicador.por_que}`,
  ].join("\n");
}

/** Tarjeta del panel del enlace: describe tu contexto y la IA propone un plan corto de sesión con el núcleo común. */
export function AsistentePlan({ entidadId }: { entidadId: string }) {
  const [contexto, setContexto] = useState("");
  const [plan, setPlan] = useState<PlanSesion | null>(null);
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState("");
  const [copiado, setCopiado] = useState(false);

  const proponer = async (txt = contexto) => {
    if (txt.trim().length < 10) return;
    setCargando(true); setError(""); setCopiado(false);
    try { setPlan(await pedirPlan(entidadId, txt.trim())); } catch (e) { setError((e as Error).message); }
    setCargando(false);
  };
  const copiar = async () => {
    if (!plan) return;
    try { await navigator.clipboard.writeText(comoTexto(plan)); setCopiado(true); } catch { setCopiado(false); }
  };

  return (
    <section className="tarjeta ia-plan" aria-labelledby="ia-plan-t">
      <div className="ia-plan-cab">
        <div>
          <span className="etiqueta roja">Asistente · nuevo</span>
          <h3 id="ia-plan-t" style={{ marginTop: 8 }}>Diseña la sesión de tu equipo</h3>
          <p className="sub" style={{ margin: 0 }}>Cuéntale quiénes van, cuánto tiempo tienen y dónde. Te propone un plan con los casos del Manual y lo que alimenta tus indicadores.</p>
        </div>
      </div>
      <textarea className="ia-plan-txt" value={contexto} onChange={(e) => setContexto(e.target.value)} rows={2} maxLength={800}
        placeholder="Ej.: gestores en territorio, poco tiempo, el lunes en el parque" aria-label="Tu contexto" />
      <div className="ia-chips" aria-label="Ejemplos">
        {EJEMPLOS.map((x) => <button key={x} className="ia-chip" onClick={() => { setContexto(x); proponer(x); }}>{x}</button>)}
      </div>
      <button className="btn" disabled={cargando || contexto.trim().length < 10} onClick={() => proponer()}>
        {cargando ? "Armando el plan con el núcleo común…" : plan ? "Proponer otra vez" : "Proponer plan"}
      </button>
      {error && <Falla msg={error} />}

      {plan && (
        <div className="ia-plan-res">
          <div className="ia-plan-titulo">
            <p className="ia-plan-h">{plan.titulo}</p>
            <p style={{ margin: "4px 0 10px" }}>{plan.objetivo}</p>
            <div className="ia-meta">
              <span><b>{plan.duracion_min}</b> min</span>
              <span>{MODALIDAD[plan.modalidad]}</span>
              <span>{plan.lugar}</span>
              <span>{plan.habilidad_nombre}</span>
            </div>
            <p className="sub" style={{ fontSize: 12.5, marginBottom: 0 }}>{plan.motivo}</p>
          </div>

          <ol className="ia-agenda">
            {plan.actividades.map((a, i) => (
              <li key={i}>
                <span className="ia-min">{a.minutos}′</span>
                <div>
                  <b>{a.nombre}</b>
                  <p>{a.como}</p>
                  {a.protocolo && (
                    <p className="ia-proto">Protocolo <b>{a.protocolo}</b>{a.pasos.length > 0 && <> · Pasos clave: {a.pasos.join(" · ")}</>}<br /><span className="sub" style={{ fontSize: 11.5 }}>Manual v3, {a.fuente}</span></p>
                  )}
                </div>
              </li>
            ))}
          </ol>

          <div className="ia-plan-pie">
            <div className="ia-caja">
              <span className="etiqueta clara">Asistencia</span>
              <p>{plan.asistencia}</p>
            </div>
            <div className="ia-caja">
              <span className="etiqueta verde">{plan.indicador.codigo}</span>
              <p><b>{plan.indicador.nombre}</b><br />{plan.indicador.por_que}</p>
            </div>
            <div className="ia-caja">
              <span className="etiqueta clara">Preparar</span>
              <ul>{plan.preparar.map((x, i) => <li key={i}>{x}</li>)}</ul>
            </div>
          </div>
          <div className="fila entre" style={{ flexWrap: "wrap", marginTop: 10 }}>
            <span className="sub" style={{ fontSize: 12 }}>{plan.proveedor === "claude" ? "Propuesto por IA (Claude) con los casos del núcleo común." : "Plantilla con los casos más afines del núcleo común (sin IA)."} Tú decides: ajústalo con tu equipo.</span>
            <button className="btn negro chico" onClick={copiar}>{copiado ? "¡Copiado!" : "Copiar el plan"}</button>
          </div>
        </div>
      )}
    </section>
  );
}
