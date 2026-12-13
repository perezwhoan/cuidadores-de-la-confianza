import type { ReactNode } from "react";
import logoInstitucional from "./assets/oficial/alcaldia-sg-bogota-negro.png";
import logoInstitucionalBlanco from "./assets/oficial/alcaldia-sg-bogota-blanco.png";
import logoCuidadoresBlanco from "./assets/oficial/cuidadores-logo-blanco.png";

/** Franja institucional superior: Alcaldía Mayor de Bogotá · Secretaría General · Bogotá. */
export function FranjaInstitucional() {
  return (
    <div className="franja-inst">
      <div className="franja-inst-in">
        <img src={logoInstitucional} alt="Alcaldía Mayor de Bogotá · Secretaría General · Bogotá" className="franja-logo" />
        <span className="franja-dep">Dirección Distrital de Calidad del Servicio</span>
      </div>
    </div>
  );
}

export function Barra({ sub, perfil, onSalir }: { titulo?: string; sub?: string; perfil?: string; onSalir?: () => void }) {
  return (
    <>
      <FranjaInstitucional />
      <header className="barra">
        <div className="barra-in">
          <div className="marca">
            <img src={logoCuidadoresBlanco} alt="Cuidadores de la Confianza" className="marca-logo" />
            <span className="marca-prog">Entrenamiento en Habilidades<br />para el Servicio</span>
          </div>
          {perfil && (
            <button className="perfil-chip" onClick={onSalir} title="Cambiar de perfil">
              Salir
            </button>
          )}
        </div>
        {sub && <div className="barra-sub"><div className="barra-sub-in">{sub}</div></div>}
      </header>
    </>
  );
}

export function Pie({ oscuro = true }: { oscuro?: boolean }) {
  return (
    <footer className={`pie-inst ${oscuro ? "" : "claro"}`}>
      <div className="pie-inst-in">
        <img src={oscuro ? logoInstitucionalBlanco : logoInstitucional} alt="Alcaldía Mayor de Bogotá · Secretaría General · Bogotá" className="pie-logo" />
        <div className="pie-cols">
          <div>
            <b>Secretaría General de la Alcaldía Mayor de Bogotá</b>
            <span>Subsecretaría de Servicio a la Ciudadanía · Dirección Distrital de Calidad del Servicio</span>
            <span>Estrategia Cuidadores de la Confianza · Política Pública Distrital de Servicio a la Ciudadanía 2026-2035</span>
          </div>
          <div>
            <b>Fuentes</b>
            <span>Casos y protocolos: Manual de Servicio a la Ciudadanía v3</span>
            <span>Cifras por entidad: tablero público de Cuidadores (corte 11/26)</span>
            <span>Datos personales: Ley 1581 de 2012</span>
          </div>
        </div>
        <p className="pie-aviso">Prototipo para el GovTech Hackathon 2026 · no es un sitio oficial · personas y actividad de ejemplo.</p>
      </div>
    </footer>
  );
}

export function Cargando({ texto = "Cargando…" }: { texto?: string }) {
  return <div className="cargando">{texto}</div>;
}

export function Progreso({ valor, color }: { valor: number | null | undefined; color?: "rojo" | "amarillo" }) {
  const v = Math.max(0, Math.min(100, valor ?? 0));
  return (
    <div className={`progreso ${color ?? ""}`} role="progressbar" aria-valuenow={v} aria-valuemin={0} aria-valuemax={100}>
      <span style={{ width: `${v}%` }} />
    </div>
  );
}

export function Volver({ onClick, children = "← Volver" }: { onClick: () => void; children?: ReactNode }) {
  return <button className="volver" onClick={onClick}>{children}</button>;
}

export function Falla({ msg }: { msg: string }) {
  return <div className="tarjeta" style={{ borderLeft: "6px solid var(--rojo)" }}><b>Algo falló.</b> <span className="sub">{msg}</span></div>;
}

export const pct = (v: number | null | undefined) => (v == null ? "—" : `${Math.round(v)} %`);
export const pct1 = (v: number | null | undefined) => (v == null ? "—" : `${Math.round(v * 100)} %`);
