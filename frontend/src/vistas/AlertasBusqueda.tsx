import { useEffect, useState } from "react";
import { panelBusquedas, ruta, type PanelBusquedas } from "../api_buscador";
import { Cargando, Progreso } from "../componentes";
import "../estilos_buscador.css";

/** Lleva al asistente de plan de sesión (panel del enlace) o al banco de temas (panel de la Secretaría), si están en la página. */
function irA(selector: string, foco?: string) {
  const el = document.querySelector(selector);
  if (!el) return false;
  el.scrollIntoView({ behavior: "smooth", block: "start" });
  if (foco) window.setTimeout(() => (document.querySelector(foco) as HTMLElement | null)?.focus({ preventScroll: true }), 450);
  return true;
}

/**
 * Tarjeta «Lo que más se busca» del panel del supervisor (C4): alerta roja arriba cuando una entidad busca
 * el mismo tema muchas veces, lo más buscado y las búsquedas sin resultado. Todo agregado, sin nombres.
 * `entidad`: la del panel de entidad; `null` en el panel de la Secretaría (todo el Distrito).
 */
export function AlertasBusqueda({ entidad, ir }: { entidad: string | null; ir: (r: string) => void }) {
  const [d, setD] = useState<PanelBusquedas | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { setD(null); panelBusquedas(entidad).then(setD).catch((e) => setError(e.message)); }, [entidad]);
  if (error) return <div className="tarjeta"><b>Lo que más se busca</b> <span className="sub">· no se pudo cargar: {error}</span></div>;
  if (!d) return <div className="tarjeta"><Cargando texto="Contando lo que más se busca…" /></div>;
  const distrito = !entidad;
  const tope = Math.max(1, ...d.mas_buscado.map((t) => t.veces_7d));

  return (
    <section className="tarjeta bus-panel" aria-labelledby="bus-panel-t">
      {d.alertas.map((a) => (
        <div key={`${a.entidad_id}-${a.tema}`} className="bus-alerta" role="alert">
          <div className="bus-alerta-cab">
            <span className="etiqueta bus-alerta-tag">Alerta roja</span>
            <span className="bus-alerta-n"><b>{a.veces}</b> búsquedas en {a.dias} días</span>
          </div>
          <p className="bus-alerta-frase">{a.frase}</p>
          <p className="bus-alerta-sub">Nadie tuvo que escribir un reporte: la falla se ve en lo que la gente busca.</p>
          <div className="bus-acciones">
            {!distrito && <button className="btn amarillo chico" onClick={() => irA(".ia-plan", ".ia-plan-txt")}>Diseñar una sesión sobre esto</button>}
            {distrito && <button className="btn amarillo chico" onClick={() => ir(`entidad/${a.entidad_id}`)}>Abrir el panel de {a.entidad}</button>}
            {distrito && <button className="btn claro chico" onClick={() => irA(".ia-temas")}>Ver el banco de temas</button>}
            {a.sugerencia && <button className="btn claro chico" onClick={() => ir(ruta(a.sugerencia!.guia))}>Guía del Manual · {a.sugerencia.protocolo}</button>}
          </div>
        </div>
      ))}

      <div className="fila entre" style={{ flexWrap: "wrap", alignItems: "flex-end", marginTop: d.alertas.length ? 14 : 0 }}>
        <div>
          <h3 id="bus-panel-t" style={{ margin: 0 }}>Lo que más se busca · {d.alcance}</h3>
          <p className="sub" style={{ margin: "4px 0 0" }}>{d.total_7d} búsquedas en los últimos {d.ventana_dias} días en el buscador del Manual.</p>
        </div>
        {!d.alertas.length && <span className="etiqueta verde">Sin alertas esta semana</span>}
      </div>

      {d.mas_buscado.length ? (
        <ol className="bus-temas">
          {d.mas_buscado.map((t) => (
            <li key={t.tema} className={t.alerta ? "alerta" : ""}>
              <div className="fila entre">
                <b>{t.alerta && <i className="bus-punto" aria-label="con alerta" />}{t.tema}</b>
                <span className="bus-veces">{t.veces_7d} <small>esta semana · {t.veces_30d} en 30 días{distrito ? ` · ${t.entidades} ${t.entidades === 1 ? "entidad" : "entidades"}` : ""}</small></span>
              </div>
              <Progreso valor={(t.veces_7d / tope) * 100} color={t.alerta ? "rojo" : "amarillo"} />
              {t.terminos.length > 0 && <p className="bus-terminos">{t.terminos.map((x) => `«${x}»`).join(" · ")}</p>}
            </li>
          ))}
        </ol>
      ) : <p className="sub">Todavía no hay búsquedas.</p>}

      {d.sin_resultado.length > 0 && (
        <div className="bus-sin">
          <h4>Se buscó y no estaba · contenido por crear</h4>
          <div className="bus-sin-lista">
            {d.sin_resultado.map((s) => (
              <span key={s.termino} className="bus-sin-chip">«{s.termino}» <b>{s.veces}</b>{distrito && <small> · {s.entidades.join(", ")}</small>}</span>
            ))}
          </div>
        </div>
      )}

      <p className="bus-privacidad">
        {d.privacidad} Alerta: {d.umbral} búsquedas o más del mismo tema en {d.ventana_dias} días. Un término solo aparece si se repitió.
        {d.hay_datos_de_ejemplo && <> <b>Incluye búsquedas de ejemplo.</b></>}
      </p>
    </section>
  );
}
