// Tipos y llamadas del frente «reto»: tu posición, encuesta antes y después, asistencia y reservas.
import { api } from "./api";

export interface Lugar { de: number; mitad_de_arriba: boolean; top_pct: number | null; puesto: number | null; mediana: number; falta?: number }
export interface Agregado { personas: number; practicas_por_persona: number | null; dominio: number | null; certificados_pct: number | null }
export interface FilaEntidad extends Agregado { id: string; nombre: string; es_mia: boolean; puesto_practica: number }
export interface Posicion {
  entidad: { id: string; nombre: string };
  yo: { practicas_mes: number; dominio: number | null; racha: number };
  suficiente: boolean; min_grupo: number;
  en_mi_entidad: { practicas?: Lugar; racha?: Lugar; dominio?: Lugar };
  mi_entidad: FilaEntidad | Record<string, never>; distrito: Agregado; entidades: FilaEntidad[];
  tablero: { listos: number | null; puesto: number | null; de: number; fuente: string };
  mensajes: string[]; privacidad: string; periodo: string;
}

export interface EstadoEncuesta {
  pedir: "antes" | "despues" | null; motivo: string | null; pregunta: string; opciones: string[];
  antes: number | null; despues: number | null; practicas_desde_antes: number; certificado: boolean; uso: string;
}

export interface SesionAg {
  id: number; titulo: string; modalidad: "presencial" | "en_vivo" | "curso"; fecha: string; hora: string; lugar: string;
  habilidad: string; organiza: string; organiza_nombre: string; para: string;
  cupo: number | null; reservados: number; quedan: number | null; es_hoy: boolean; registro_abierto: boolean; es_ejemplo: boolean;
  mi_reserva?: boolean; asisti?: boolean;
}
export interface Certificacion { sesiones_vigencia: number; requeridas: number; certificado: boolean; faltan: number }
export interface Agenda { hoy: string; sesiones: SesionAg[]; certificacion: Certificacion; nota: string }
export interface ResultadoAsistencia { ok: boolean; sesion: SesionAg; certificacion: Certificacion; recien_certificado: boolean; mensaje: string; encuesta: EstadoEncuesta }
export interface PanelSesion extends SesionAg {
  codigo: string | null; abierta: boolean; abierta_en: string | null; registrados: number;
  por_entidad: Record<string, number>; personas: { nombre: string; hora: string; metodo: string; reservo: boolean }[];
  otras_entidades: number | null; reservaron_sin_registro: number; privacidad: string;
}
export interface Gestion { hoy: PanelSesion[]; proximas: SesionAg[] }

export const retoApi = {
  posicion: () => api<Posicion>("/reto/posicion"),
  encuesta: () => api<EstadoEncuesta>("/reto/encuesta"),
  responderEncuesta: (momento: "antes" | "despues", puntaje: number) => api<{ ok: boolean }>("/yo/encuesta", { body: { momento, puntaje } }),
  sesiones: () => api<Agenda>("/reto/sesiones"),
  reservar: (id: number) => api<{ sesion: SesionAg; mensaje: string }>(`/reto/sesiones/${id}/reserva`, { method: "POST" }),
  cancelar: (id: number) => api<{ sesion: SesionAg; mensaje: string }>(`/reto/sesiones/${id}/reserva`, { method: "DELETE" }),
  asistir: (codigo: string, metodo: "codigo" | "qr") => api<ResultadoAsistencia>("/reto/asistencia", { body: { codigo, metodo } }),
  gestion: () => api<Gestion>("/reto/gestion"),
  panel: (id: number) => api<PanelSesion>(`/reto/sesiones/${id}/panel`),
  abrir: (id: number) => api<PanelSesion>(`/reto/sesiones/${id}/abrir`, { method: "POST" }),
  cerrar: (id: number) => api<PanelSesion>(`/reto/sesiones/${id}/cerrar`, { method: "POST" }),
  crear: (s: { titulo: string; modalidad: string; habilidad: string; cupo: number | null; lugar: string }) => api<PanelSesion>("/reto/sesiones", { body: s }),
};

export const MODALIDAD: Record<SesionAg["modalidad"], string> = { presencial: "Presencial", en_vivo: "En vivo", curso: "Curso virtual" };
