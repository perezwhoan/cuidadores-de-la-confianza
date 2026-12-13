import { useEffect, useState } from "react";
import { pedirTemas, type BancoTemas as Datos } from "../api_ia";
import { Cargando, Falla } from "../componentes";
import "../estilos_ia.css";

/** Banco de retos («me pasó esto») agrupado en temas por la IA, para la Secretaría. */
export function BancoTemas({ entidad }: { entidad?: string }) {
  const [d, setD] = useState<Datos | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { pedirTemas(entidad).then(setD).catch((e) => setError(e.message)); }, [entidad]);
  if (error) return <Falla msg={error} />;
  if (!d) return <div className="tarjeta"><Cargando texto="Agrupando los retos por tema…" /></div>;
  const tecnicos = d.grupos.filter((g) => g.tipo === "tecnico").reduce((s, g) => s + g.cuantos, 0);

  return (
    <section className="tarjeta ia-temas" aria-labelledby="ia-temas-t">
      <div className="fila entre" style={{ flexWrap: "wrap", alignItems: "flex-end" }}>
        <div>
          <span className="etiqueta roja">De abajo hacia arriba</span>
          <h3 id="ia-temas-t" style={{ margin: "8px 0 2px" }}>Banco de retos por temas</h3>
          <p className="sub" style={{ margin: 0 }}>{d.total} reportes «me pasó esto» en {d.grupos.length} temas · {tecnicos} van al dueño del trámite y {d.total - tecnicos} alimentan el entrenamiento.</p>
        </div>
      </div>
      <div className="ia-temas-grilla">
        {d.grupos.map((g) => (
          <article key={g.tema} className={`ia-tema ${g.tipo}`}>
            <div className="fila entre">
              <span className={`etiqueta ${g.tipo === "tecnico" ? "" : "roja"}`}>{g.tipo === "tecnico" ? "Técnico" : "De atención"}</span>
              <span className="ia-cuantos">{g.cuantos}</span>
            </div>
            <h4>{g.tema}</h4>
            <p>{g.resumen}</p>
            {g.protocolo && <p className="ia-proto">Entrenar con <b>{g.protocolo.nombre}</b> · {g.habilidad_nombre}</p>}
            <p className="ia-accion"><b>Qué hacer:</b> {g.accion}</p>
            <div className="ia-ents">{g.entidades.map((e) => <span key={e.id}>{e.id} · {e.cuantos}</span>)}</div>
            <details>
              <summary>Ver {g.ejemplos.length === 1 ? "el reporte" : `${g.ejemplos.length} ejemplos`}</summary>
              <ul>{g.ejemplos.map((x, i) => <li key={i}>{x}</li>)}</ul>
            </details>
          </article>
        ))}
      </div>
      <p className="sub" style={{ fontSize: 12, marginBottom: 0 }}>
        {d.proveedor === "claude" ? "Temas propuestos por IA (Claude)." : "Temas armados con reglas sencillas (sin IA)."} {d.aviso}
      </p>
    </section>
  );
}
