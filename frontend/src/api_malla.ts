// Tipos y llamada de Malla: la malla curricular dibujada como un mapa de transporte.
// El nombre visible de cada estación es su tema (`tema`, completo; `corto`, para el mapa).
import { api, type Habilidad } from "./api";

export type EstadoEstacion = "hecha" | "en_curso" | "por_hacer";
export interface Material { tipo: "pdf" | "clase"; titulo: string; url: string; sugerido: boolean }
export interface Estacion {
  id: string; tipo: "estacion" | "portal"; tema: string; corto: string; que_aprendes: string;
  habilidad: Habilidad | null; habilidad_nombre: string; modalidad?: "en_vivo" | "presencial"; ciclo: number;
  protocolos: string[]; protocolos_detalle?: { id: string; nombre: string }[]; fuente: string; material: Material[];
  estado: EstadoEstacion; mejor_puntaje?: number | null; enlace: string | null; troncal_id: string;
}
export interface Avance { hechas: number; en_curso: number; total: number; pct: number }
export interface Troncal {
  id: string; troncal: string; enfoque: string; color: string; ciclo: number; descripcion: string;
  estaciones: Estacion[]; avance: Avance;
}
export interface Proxima { estacion_id: string; tema: string; corto: string; troncal_id: string; troncal: string; color: string; motivo: string; enlace: string | null }
export interface MallaDatos {
  nombre: string; version: string; nota: string; aviso_material: string; ciclos: Record<string, string>; fuentes: string[];
  troncales: Troncal[]; resumen: Avance; proxima: Proxima | null; como_se_calcula: string;
}

export const mallaApi = { mia: () => api<MallaDatos>("/yo/malla") };
