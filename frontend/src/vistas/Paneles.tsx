import { useEffect, useState } from "react";
import { api, NOMBRE_HAB, type Banco, type Ficha, type Habilidad, type Indicadores, type Yo } from "../api";
import { Cargando, Falla, Progreso, Volver, pct, pct1 } from "../componentes";
import { SesionDelDia } from "./Reto";
import { AsistentePlan } from "./AsistentePlan";
import { BancoTemas } from "./BancoTemas";
import { RespiraPanel } from "./Bienestar";
import { AlertasBusqueda } from "./AlertasBusqueda";

const HABS: Habilidad[] = ["tecnica", "socioemocional", "estrategica"];

async function descargarCSV(entidad: string | null) {
  const txt = await api<string>(`/indicadores?formato=csv${entidad ? `&entidad=${entidad}` : ""}`, { texto: true });
  const url = URL.createObjectURL(new Blob(["﻿" + txt], { type: "text/csv;charset=utf-8" }));
  const a = document.createElement("a");
  a.href = url; a.download = `fichas_cuidadores_${entidad ?? "distrito"}_${new Date().toISOString().slice(0, 10)}.csv`;
  a.click(); URL.revokeObjectURL(url);
}

function Kpis({ k }: { k: Indicadores }) {
  const m = k.meta_entidad;
  return (
    <div className="grilla-4">
      <div className="tarjeta">
        <span className="etiqueta clara">Meta de la política (10 %)</span>
        {m.meta_personas ? (
          <>
            <p style={{ margin: "12px 0 6px" }}><span className="cifra verde">{m.certificados}</span> <span className="sub">de {m.meta_personas} personas</span></p>
            <Progreso valor={m.avance_pct} />
            <p className="sub" style={{ fontSize: 12 }}>Equipo de servicio: {m.equipo_servicio} (dato de ejemplo)</p>
          </>
        ) : <p className="sub">{m.nota}</p>}
      </div>
      <div className="tarjeta">
        <span className="etiqueta clara">Recordación a 3 meses</span>
        <p style={{ margin: "12px 0 6px" }}><span className="cifra">{pct(k.recordacion_3_meses.pct)}</span></p>
        <p className="sub" style={{ fontSize: 12 }}>{k.recordacion_3_meses.recuerdan} de {k.recordacion_3_meses.respondieron} aciertan el repaso de 90 días. Hoy no se mide.</p>
      </div>
      <div className="tarjeta">
        <span className="etiqueta clara">Uso activo (30 días)</span>
        <p style={{ margin: "12px 0 6px" }}><span className="cifra">{pct(k.uso_activo.pct)}</span></p>
        <p className="sub" style={{ fontSize: 12 }}>{k.uso_activo.activos_30_dias} de {k.uso_activo.con_acceso} con acceso.</p>
      </div>
      <div className="tarjeta">
        <span className="etiqueta clara">Satisfacción de los servidores</span>
        <p style={{ margin: "12px 0 6px" }}><span className="cifra verde">{k.satisfaccion_servidores.cambio_pct == null ? "—" : `${k.satisfaccion_servidores.cambio_pct > 0 ? "+" : ""}${k.satisfaccion_servidores.cambio_pct} %`}</span></p>
        <p className="sub" style={{ fontSize: 12 }}>De {k.satisfaccion_servidores.antes ?? "—"} a {k.satisfaccion_servidores.despues ?? "—"} sobre 5. Recurrentes: {pct(k.recurrentes.pct)}.</p>
      </div>
    </div>
  );
}

function Dominio({ d }: { d: Record<Habilidad, number | null> }) {
  return (
    <div className="tarjeta">
      <h3>Dominio por habilidad (prácticas)</h3>
      {HABS.map((h) => (
        <div className="habilidad" key={h}>
          <div className="fila entre"><b>{NOMBRE_HAB[h]}</b><span>{pct1(d[h])}</span></div>
          <Progreso valor={(d[h] ?? 0) * 100} color={(d[h] ?? 0) < 0.65 ? "rojo" : undefined} />
        </div>
      ))}
      <p className="sub" style={{ fontSize: 12.5 }}>La habilidad en rojo es la que conviene reforzar en las próximas sesiones.</p>
    </div>
  );
}

function BancoRetos({ b }: { b: Banco }) {
  return (
    <div className="tarjeta">
      <div className="fila entre"><h3>Banco de retos («me pasó esto»)</h3><span className="sub">{b.por_tipo.tecnico ?? 0} técnicos · {b.por_tipo.humano ?? 0} de atención</span></div>
      {b.recientes.map((r) => (
        <div key={r.id} className="criterio">
          <span className={r.tipo === "tecnico" ? "marca-ok" : "marca-no"} style={{ background: r.tipo === "tecnico" ? "var(--negro)" : "var(--rojo)", fontSize: 11 }}>{r.tipo === "tecnico" ? "T" : "A"}</span>
          <div style={{ fontSize: 14 }}>{r.texto}<br /><span className="sub" style={{ fontSize: 12 }}>{r.fecha} · {r.entidad_id} · {r.habilidad ? NOMBRE_HAB[r.habilidad as Habilidad] : ""}</span></div>
        </div>
      ))}
      <p className="sub" style={{ fontSize: 12.5 }}>Lo técnico va al dueño del trámite; lo de atención alimenta el plan de entrenamiento del año siguiente.</p>
    </div>
  );
}

function Fichas({ fs, entidad }: { fs: Ficha[]; entidad: string | null }) {
  return (
    <div className="tarjeta">
      <div className="fila entre" style={{ flexWrap: "wrap" }}>
        <div><h3>Fichas de indicadores · listas para reportar</h3><p className="sub" style={{ margin: 0 }}>Comité Institucional de Gestión y Desempeño (trimestral), PIC y FURAG (anual). Sin trabajo extra.</p></div>
        <button className="btn negro chico" onClick={() => descargarCSV(entidad)}>Descargar CSV</button>
      </div>
      <div style={{ overflowX: "auto", marginTop: 10 }}>
        <table>
          <thead><tr><th>Indicador</th><th>Valor</th><th>Política MIPG</th><th>Reemplaza</th></tr></thead>
          <tbody>
            {fs.map((f) => (
              <tr key={f.codigo}>
                <td><b>{f.codigo}</b> · {f.nombre}<br /><span className="sub" style={{ fontSize: 12 }}>{f.formula}</span></td>
                <td><b>{f.valor == null ? "—" : `${f.valor} ${f.unidad}`}</b><br /><span className="sub" style={{ fontSize: 12 }}>{f.numerador ?? "—"} / {f.denominador ?? "—"}</span></td>
                <td style={{ fontSize: 13 }}>{f.politica_mipg}</td>
                <td style={{ fontSize: 13 }}>{f.reemplaza}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

interface PanelEntidadData {
  entidad: { id: string; nombre: string; listos_tablero_11_26: number };
  indicadores: Indicadores; fichas: Ficha[];
  gente: { id: string; nombre: string; canal: string; vinculo: string; certificado: boolean; racha: number }[];
  banco_de_retos: Banco;
  paquete: { nombre: string; mision: string; linea_base_encuesta: string; nota: string } | null;
}

export function PanelEntidad({ entidadId, yo, ir }: { entidadId: string; yo: Yo; ir: (r: string) => void }) {
  const [d, setD] = useState<PanelEntidadData | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { setD(null); api<PanelEntidadData>(`/entidades/${entidadId}/panel`).then(setD).catch((e) => setError(e.message)); }, [entidadId]);
  if (error) return <Falla msg={error} />;
  if (!d) return <Cargando />;
  const k = d.indicadores;
  return (
    <>
      {yo.rol === "secretaria" && <Volver onClick={() => ir("distrito")}>← Todo el Distrito</Volver>}
      <span className="etiqueta roja">Panel de la entidad</span>
      <p className="titulo-grande">{d.entidad.nombre}</p>
      <p className="sub">Tablero público (corte 11/26): <b>{d.entidad.listos_tablero_11_26}</b> servidores listos para certificarse. Abajo, los datos del prototipo (de ejemplo).</p>
      {d.paquete && <div className="aviso" style={{ margin: "10px 0" }}><b>Línea de base ciudadana:</b> {d.paquete.linea_base_encuesta}</div>}
      <AlertasBusqueda entidad={d.entidad.id} ir={ir} />
      <SesionDelDia ir={ir} />
      <Kpis k={k} />
      <div className="grilla-4" style={{ alignItems: "start" }}>
        <Dominio d={k.dominio_por_habilidad} />
        <div className="tarjeta">
          <h3>Tu gente ({d.gente.length})</h3>
          <p className="sub" style={{ marginTop: 0 }}>Solo para gestionar la certificación. No se muestran puntajes individuales.</p>
          <div style={{ maxHeight: 300, overflowY: "auto" }}>
            <table>
              <tbody>
                {d.gente.map((g) => <tr key={g.id}><td>{g.nombre}<br /><span className="sub" style={{ fontSize: 12 }}>{g.canal} · {g.vinculo}</span></td><td>{g.certificado ? <span className="ok">Certificado</span> : <span className="sub">En curso</span>}</td></tr>)}
              </tbody>
            </table>
          </div>
        </div>
      </div>
      <AsistentePlan entidadId={d.entidad.id} />
      <BancoRetos b={d.banco_de_retos} />
      <RespiraPanel entidad={entidadId} />
      <Fichas fs={d.fichas} entidad={d.entidad.id} />
    </>
  );
}

interface PanelDistritoData {
  aviso: string; total_listos_tablero_11_26: number; fuente_tablero: string;
  indicadores_distrito: Indicadores; fichas: Ficha[];
  entidades: { id: string; nombre: string; listos_tablero_11_26: number; con_paquete: boolean; indicadores?: { avance_meta_pct: number | null; uso_activo_pct: number | null; recordacion_pct: number | null; dominio: Record<Habilidad, number | null> } }[];
  banco_de_retos: Banco;
}

export function PanelDistrito({ ir }: { ir: (r: string) => void }) {
  const [d, setD] = useState<PanelDistritoData | null>(null);
  const [error, setError] = useState("");
  const [ver, setVer] = useState(12);
  useEffect(() => { api<PanelDistritoData>("/distrito/panel").then(setD).catch((e) => setError(e.message)); }, []);
  if (error) return <Falla msg={error} />;
  if (!d) return <Cargando />;
  const max = Math.max(...d.entidades.map((e) => e.listos_tablero_11_26));
  return (
    <>
      <span className="etiqueta roja">Secretaría General · Dirección de Calidad del Servicio</span>
      <p className="titulo-grande">Lo que ve la Secretaría</p>
      <p className="sub">{d.aviso}</p>
      <div className="tarjeta amarilla fila entre" style={{ flexWrap: "wrap" }}>
        <div><span className="cifra">{d.total_listos_tablero_11_26.toLocaleString("es-CO")}</span> <b>servidores listos para certificarse</b><br /><span style={{ fontSize: 12.5 }}>{d.fuente_tablero}</span></div>
        <div><span className="cifra">{d.entidades.length}</span> <b>entidades</b></div>
      </div>
      <AlertasBusqueda entidad={null} ir={ir} />
      <h3 style={{ margin: "18px 0 0" }}>Los cuatro indicadores del reto · entidades piloto (datos de ejemplo)</h3>
      <Kpis k={d.indicadores_distrito} />
      <div className="grilla-4" style={{ alignItems: "start" }}>
        <div className="tarjeta" style={{ gridColumn: "span 2" }}>
          <h3>Entidades frente a frente</h3>
          <p className="sub" style={{ marginTop: 0 }}>Listos para certificarse según el tablero público. Las resaltadas ya tienen su paquete en la plataforma.</p>
          <table>
            <thead><tr><th>Entidad</th><th>Listos (11/26)</th><th>Práctica</th></tr></thead>
            <tbody>
              {d.entidades.slice(0, ver).map((e) => (
                <tr key={e.id} className={e.con_paquete ? "destacada" : ""} style={{ cursor: e.con_paquete ? "pointer" : "default" }} onClick={() => e.con_paquete && ir(`entidad/${e.id}`)}>
                  <td>{e.nombre}{e.con_paquete && <> · <span style={{ color: "var(--rojo)" }}>ver panel →</span></>}</td>
                  <td style={{ minWidth: 120 }}><b>{e.listos_tablero_11_26}</b><Progreso valor={(e.listos_tablero_11_26 / max) * 100} color="amarillo" /></td>
                  <td style={{ fontSize: 13 }}>{e.indicadores ? <>Uso {pct(e.indicadores.uso_activo_pct)} · Recuerdo {pct(e.indicadores.recordacion_pct)}<br />Más floja: <b>{NOMBRE_HAB[(Object.entries(e.indicadores.dominio).filter(([, v]) => v != null).sort((a, b) => (a[1] ?? 0) - (b[1] ?? 0))[0]?.[0] ?? "tecnica") as Habilidad]}</b></> : <span className="sub">Sin paquete aún</span>}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {ver < d.entidades.length && <button className="btn claro chico" style={{ marginTop: 10 }} onClick={() => setVer(d.entidades.length)}>Ver las {d.entidades.length}</button>}
        </div>
        <Dominio d={d.indicadores_distrito.dominio_por_habilidad} />
      </div>
      <SesionDelDia ir={ir} />
      <BancoTemas />
      <BancoRetos b={d.banco_de_retos} />
      <RespiraPanel entidad={null} />
      <Fichas fs={d.fichas} entidad={null} />
    </>
  );
}
