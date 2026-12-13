// Cliente de la API. En producción, el token de Entra ID reemplaza el encabezado de demo.
export const API = (import.meta.env.VITE_API_URL as string | undefined) ?? "/api";

let perfil = localStorage.getItem("perfil") ?? "";
export const getPerfil = () => perfil;
export const setPerfil = (p: string) => {
  perfil = p;
  if (p) localStorage.setItem("perfil", p);
  else localStorage.removeItem("perfil");
};

export async function api<T>(ruta: string, opciones: { method?: string; body?: unknown; texto?: boolean } = {}): Promise<T> {
  const r = await fetch(`${API}${ruta}`, {
    method: opciones.method ?? (opciones.body ? "POST" : "GET"),
    headers: { "Content-Type": "application/json", "X-Demo-Usuario": perfil },
    body: opciones.body ? JSON.stringify(opciones.body) : undefined,
  });
  if (!r.ok) {
    let msg = `Error ${r.status}`;
    try { msg = (await r.json()).detail ?? msg; } catch { /* sin cuerpo */ }
    throw new Error(typeof msg === "string" ? msg : JSON.stringify(msg));
  }
  return (opciones.texto ? await r.text() : await r.json()) as T;
}

// ---------------------------------------------------------------- tipos de la API
export type Habilidad = "tecnica" | "socioemocional" | "estrategica";
export const NOMBRE_HAB: Record<Habilidad, string> = { tecnica: "Técnica", socioemocional: "Socioemocional", estrategica: "Estratégica" };

export interface Perfil { id: string; nombre: string; entidad_id: string; rol: string; canal: string }
export interface Yo {
  id: string; nombre: string; rol: string; canal: string; vinculo: string;
  entidad: { id: string; nombre: string } | null;
  puntos: number; racha: number;
  niveles: Record<Habilidad, { nivel: number; nombre: string }>;
  insignias: { codigo: string; nombre: string; fecha: string }[];
  repasos_pendientes: number;
  certificacion: { sesiones_vigencia: number; requeridas: number; certificado: boolean; faltan: number; vence: string };
}
export interface Recomendacion { habilidad: Habilidad; habilidad_nombre: string; habilidad_lo: string; nivel: number; nivel_nombre: string; motivo: string; dominio: Record<Habilidad, number | null> }
export interface Escenario { titulo: string; situacion: string; lo_que_dice: string; pregunta: string }
export interface PracticaNueva { id: number; escenario: Escenario; caso_id: string; habilidad: Habilidad; habilidad_nombre: string; protocolo: string; proveedor: string }
export interface Resultado {
  practica_id: number; puntaje: number; puntos_ganados: number; puntos_totales: number; racha: number;
  evaluacion: { criterios: { criterio: string; cumple: boolean; comentario: string }[]; errores_detectados: string[]; retro: string };
  insignias_nuevas: { codigo: string; nombre: string }[];
  nivel_sube: { habilidad: string; nivel: number; nivel_nombre: string } | null;
  protocolo: string; fuente: string; proveedor: string;
}
export interface PreguntaRepaso { id: number; tipo: string; protocolo: string; pregunta: string; opciones: string[] }
export interface Guia { caso_id: string; protocolo: string; poblacion: string; habilidad: Habilidad; pasos: string[]; no_hacer: string[]; fuente: string; video: string | null }
export interface Ficha { codigo: string; nombre: string; formula: string; numerador: number | null; denominador: number | null; valor: number | null; unidad: string; periodicidad: string; fuente: string; politica_mipg: string; reemplaza: string }
export interface Indicadores {
  cuidadores_con_acceso: number;
  satisfaccion_servidores: { antes: number | null; despues: number | null; cambio_pct: number | null };
  recurrentes: { certificados_anio: number; con_certificacion_anterior: number; pct: number | null };
  recordacion_3_meses: { respondieron: number; recuerdan: number; pct: number | null };
  uso_activo: { activos_30_dias: number; con_acceso: number; pct: number | null };
  meta_entidad: { equipo_servicio: number | null; meta_pct: number; meta_personas: number | null; certificados: number; avance_pct: number | null; cumple: boolean | null; nota: string | null };
  cobertura_pic: { con_actividad: number; equipo_servicio: number | null; pct: number | null };
  dominio_por_habilidad: Record<Habilidad, number | null>;
  casos_a_reforzar: { caso_id: string; veces_bajo_60: number }[];
}
export interface Banco { total: number; por_tipo: Record<string, number>; por_habilidad: Record<string, number>; recientes: { id: number; entidad_id: string; tipo: string; habilidad: string | null; texto: string; fecha: string }[] }
