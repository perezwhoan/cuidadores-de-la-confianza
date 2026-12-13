// Tipos y llamadas de Amador, el embajador. La conversación vive solo en el navegador: se manda el historial en cada turno.
import { api } from "./api";

export interface AmadorInicio { saludo: string; sugeridas: string[]; aviso: string; proveedor: "claude" | "ejemplo"; privacidad: string; croma?: boolean }
export interface NormaMencionada { clave: string; nombre: string; tipo: string; fuente_sugerida: string; titulo_oficial: string | null; nota?: string }
export interface VerificacionCroma { norma: string; encontrada: boolean; que_dice: string; fuente: string; enlace: string }
/** Verificación de normas: «verificado» solo si vino de la fuente oficial por Croma; si no, «por_verificar». */
export interface BloqueCroma {
  estado: "verificado" | "por_verificar"; quien: string; normas: NormaMencionada[]; verificaciones: VerificacionCroma[];
  que_decir: string; aviso: string; configurado: boolean;
}
export interface MensajeAmador { quien: "yo" | "amador"; texto: string }
export interface RespuestaAmador {
  respuesta: string; pasos: string[]; que_decir: string; evitar: string[]; remitir: string;
  protocolo: { caso_id: string; nombre: string; fuente: string; guia: string };
  riesgo: "ninguno" | "servidor" | "emergencia"; ofrecer_respira: boolean; emergencia_123: boolean;
  proveedor: "claude" | "ejemplo"; quien_respondio: string; croma?: BloqueCroma | null;
}

export const getAmador = () => api<AmadorInicio>("/amador");
export const hablarConAmador = (mensajes: MensajeAmador[], caso_anterior: string | null) =>
  api<RespuestaAmador>("/amador/chat", { body: { mensajes, caso_anterior } });
