// Puerta de las vistas de bienestar y avatar (para que App.tsx solo necesite una línea de ruta).
import { AvatarVista } from "./Avatar";
import { Respira } from "./Respira";

export { AccesoRespira, RespiraPanel } from "./Respira";
export { AvatarSaludo, AvatarPasaporte, AvatarSVG } from "./Avatar";

export const VISTAS_BIENESTAR = ["respira", "avatar"];

export function Bienestar({ vista, param, ir }: { vista: string; param?: string; ir: (r: string) => void }) {
  return vista === "avatar" ? <AvatarVista ir={ir} /> : <Respira ir={ir} origen={param} />;
}
