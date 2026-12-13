// Tipos y llamadas del frente de IA: práctica conversacional, plan de sesión y banco de retos en temas.
import { api, type Escenario, type Habilidad, type Resultado } from "./api";

export interface TurnoChat { quien: "ciudadano" | "servidor"; texto: string; animo?: number; por_que?: string }
export interface Conversacion {
  id: number; escenario: Escenario; caso_id: string; habilidad: Habilidad; habilidad_nombre: string; protocolo: string;
  turnos: TurnoChat[]; animo: number; animo_nombre: string; animos: string[];
  turno_servidor: number; turnos_max: number; turnos_min: number;
  puede_responder: boolean; puede_terminar: boolean; terminada: boolean; proveedor: string;
}
export interface ResultadoConversacion extends Resultado {
  modo: "conversacion"; animo_inicial: number; animo_final: number; animo_final_nombre: string; turnos: TurnoChat[];
}

export const iniciarConversacion = (habilidad?: string) =>
  api<Conversacion>("/conversacion", { body: { habilidad: habilidad || null } });
export const enviarTurno = (id: number, texto: string) => api<Conversacion>(`/conversacion/${id}/turno`, { body: { texto } });
export const terminarConversacion = (id: number) =>
  api<ResultadoConversacion>(`/conversacion/${id}/terminar`, { method: "POST" });

export interface ActividadPlan { nombre: string; minutos: number; caso_id: string; como: string; protocolo: string | null; fuente: string | null; pasos: string[] }
export interface PlanSesion {
  titulo: string; objetivo: string; duracion_min: number; modalidad: "presencial" | "en_vivo" | "curso"; lugar: string;
  actividades: ActividadPlan[]; preparar: string[]; asistencia: string;
  indicador: { codigo: string; nombre: string; por_que: string };
  habilidad: Habilidad; habilidad_nombre: string; motivo: string; proveedor: string;
}
export const pedirPlan = (entidadId: string, contexto: string) =>
  api<PlanSesion>(`/entidades/${entidadId}/plan-sesion`, { body: { contexto } });

export interface GrupoRetos {
  tema: string; tipo: "tecnico" | "humano"; habilidad: Habilidad; habilidad_nombre: string; resumen: string; accion: string;
  cuantos: number; entidades: { id: string; cuantos: number }[]; protocolo: { caso_id: string; nombre: string } | null; ejemplos: string[];
}
export interface BancoTemas { entidad: string; aviso: string; grupos: GrupoRetos[]; total: number; proveedor: string }
export const pedirTemas = (entidad?: string) => api<BancoTemas>(`/banco-de-retos/temas${entidad ? `?entidad=${entidad}` : ""}`);
