// Tipos y llamadas de bienestar («Respira») y del avatar.
import { api } from "./api";

export type Fase = "inhala" | "sosten" | "exhala";
export interface Ejercicio { codigo: string; nombre: string; detalle: string; fases: { fase: Fase; seg: number }[] }
export interface Tecnica { codigo: string; titulo: string; como: string }
export interface Ruta { codigo: string; nombre: string; telefono: string | null; detalle: string; fuente: string; verificado: boolean }
export interface RespiraData { ejercicios: Ejercicio[]; tecnicas: Tecnica[]; rutas: Ruta[]; aviso: string; privacidad: string }
export type Recurso = "respiracion" | "tecnica_rapida" | "rutas";
export type Origen = "inicio" | "ayuda" | "directo";

export interface RespiraAgregado {
  entidad: string; minimo_grupo: number; total: number | null;
  por_mes: { periodo: string; veces: number | null }[];
  por_recurso: Record<Recurso, number | null>;
  desde_ayuda_en_caliente: number | null;
  nota: string; para_sst: string;
  por_entidad?: { id: string; nombre: string; veces: number | null }[];
}

export interface Accesorio { codigo: string; nombre: string; desbloqueado: boolean; como: string; progreso: number; detalle_progreso: string | null }
export interface AvatarData {
  color: string; accesorios: string[]; colores: Record<string, string>; catalogo: Accesorio[];
  grupo_cabeza: string[]; guardado: boolean; desbloqueados: number; total: number;
}

export const getRespira = () => api<RespiraData>("/bienestar/respira");
export const contarUso = (recurso: Recurso, origen: Origen) =>
  api<{ ok: boolean }>("/bienestar/respira/uso", { body: { recurso, origen } }).catch(() => null); // si falla, no molesta a la persona
export const getRespiraAgregado = (entidad: string | null) =>
  api<RespiraAgregado>(`/bienestar/respira/agregado${entidad ? `?entidad=${encodeURIComponent(entidad)}` : ""}`);
export const getAvatar = () => api<AvatarData>("/yo/avatar");
export const guardarAvatar = (color: string, accesorios: string[]) =>
  api<AvatarData>("/yo/avatar", { method: "PUT", body: { color, accesorios } });

// Accesorios que la persona ya vio desbloqueados (para marcar «¡nuevo!»). Va en el navegador, no en el servidor.
const CLAVE_VISTOS = "avatar_vistos";
export function accesoriosVistos(perfil: string): Set<string> {
  try { return new Set(JSON.parse(localStorage.getItem(`${CLAVE_VISTOS}:${perfil}`) ?? "[]")); } catch { return new Set(); }
}
export function marcarVistos(perfil: string, codigos: string[]) {
  localStorage.setItem(`${CLAVE_VISTOS}:${perfil}`, JSON.stringify(codigos));
}
