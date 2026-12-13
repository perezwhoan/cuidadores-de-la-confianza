// Tipos y llamadas de Amador, el embajador. La conversación vive solo en el navegador: se manda el historial en cada turno.
import { api } from "./api";

export interface AmadorInicio { saludo: string; sugeridas: string[]; aviso: string; proveedor: "claude" | "ejemplo"; privacidad: string }
export interface MensajeAmador { quien: "yo" | "amador"; texto: string }
export interface RespuestaAmador {
  respuesta: string; pasos: string[]; que_decir: string; evitar: string[]; remitir: string;
  protocolo: { caso_id: string; nombre: string; fuente: string; guia: string };
  riesgo: "ninguno" | "servidor" | "emergencia"; ofrecer_respira: boolean; emergencia_123: boolean;
  proveedor: "claude" | "ejemplo"; quien_respondio: string;
}

export const getAmador = () => api<AmadorInicio>("/amador");
export const hablarConAmador = (mensajes: MensajeAmador[], caso_anterior: string | null) =>
  api<RespuestaAmador>("/amador/chat", { body: { mensajes, caso_anterior } });
