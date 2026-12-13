// Tipos y llamadas del buscador de manuales y protocolos, y de sus alertas para el supervisor (ronda 2, C3 y C4).
import { api } from "./api";

export interface Sugerencia { caso_id: string; protocolo: string; habilidad: string; guia: string; practica: string }
export interface ResultadoBusqueda {
  id: string; tipo: "protocolo" | "entidad"; titulo: string; fragmento: string; fuente: string;
  vista: string; accion: string; practica: string | null; habilidad: string | null; habilidad_nombre: string | null;
  entidad_id: string | null; caso_id: string | null; relevancia: number;
}
export interface RespuestaBusqueda {
  consulta: string; tema: string; terminos: string[]; total: number;
  resultados: ResultadoBusqueda[]; sugerencia: Sugerencia | null; privacidad: string;
}
export interface AlertaBusqueda { entidad_id: string; entidad: string; tema: string; veces: number; dias: number; frase: string; sugerencia: Sugerencia | null }
export interface TemaBuscado { tema: string; veces_7d: number; veces_30d: number; entidades: number; terminos: string[]; alerta: boolean; sugerencia: Sugerencia | null }
export interface PanelBusquedas {
  alcance: string; entidad_id: string | null; ventana_dias: number; umbral: number; total_7d: number;
  alertas: AlertaBusqueda[]; mas_buscado: TemaBuscado[];
  sin_resultado: { termino: string; veces: number; entidades: string[] }[];
  hay_datos_de_ejemplo: boolean; privacidad: string;
}

export const buscar = (q: string, registrar = true) =>
  api<RespuestaBusqueda>(`/buscar?q=${encodeURIComponent(q)}${registrar ? "" : "&registrar=false"}`);

export const panelBusquedas = (entidad?: string | null) =>
  api<PanelBusquedas>(`/panel/alertas-busqueda${entidad ? `?entidad=${encodeURIComponent(entidad)}` : ""}`);

/** «#/guias/C3-2.7» → «guias/C3-2.7», que es lo que recibe `ir`. */
export const ruta = (hash: string) => hash.replace(/^#\/?/, "");
