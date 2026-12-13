import { useEffect, useState } from "react";
import { api, type Perfil } from "../api";
import { FranjaInstitucional, Pie } from "../componentes";
import logoColor from "../assets/oficial/cuidadores-logo.png";

const ROL: Record<string, string> = { cuidador: "Cuidador", enlace: "Enlace de la entidad", secretaria: "Secretaría General" };
const CANAL: Record<string, string> = { telefonico: "Línea telefónica", presencial: "Punto presencial", virtual: "Canal virtual", calle: "Territorio" };
const ENT: Record<string, string> = { SDM: "Movilidad", UAECOBB: "Bomberos", SG: "Secretaría General" };

export function Entrar({ onEntrar }: { onEntrar: (p: Perfil) => void }) {
  const [perfiles, setPerfiles] = useState<Perfil[]>([]);
  const [paso, setPaso] = useState<"inicio" | "cuentas">("inicio");
  const [error, setError] = useState("");

  useEffect(() => { api<Perfil[]>("/demo/perfiles").then(setPerfiles).catch((e) => setError(e.message)); }, []);

  return (
    <div className="entrada-inst">
      <FranjaInstitucional />
      <section className="hero-inst">
        <div className="hero-inst-in">
          <div>
            <h1 className="hero-titulo">Entrenamientos en Habilidades<br /><span>para el Servicio</span></h1>
            <p className="hero-txt">Tu entrenamiento sigue entre sesiones: practica cinco minutos al día con casos reales del Manual de Servicio a la Ciudadanía y mira cómo avanzas tú, tu entidad y el Distrito.</p>
          </div>
          <div className="caja-inst">
            <img src={logoColor} alt="Cuidadores de la Confianza" className="logo-color" />
            {paso === "inicio" ? (
              <>
                <button className="ms-btn" onClick={() => setPaso("cuentas")} style={{ marginTop: 14 }}>
                  <span className="ms-logo"><span style={{ background: "#f25022" }} /><span style={{ background: "#7fba00" }} /><span style={{ background: "#00a4ef" }} /><span style={{ background: "#ffb900" }} /></span>
                  Ingresa con tu cuenta institucional
                </button>
                <p className="sub" style={{ fontSize: 12, marginTop: 10, textAlign: "center" }}>Con la cuenta de Microsoft de tu entidad (Entra ID). En este prototipo, la entrada se simula con perfiles de ejemplo.</p>
              </>
            ) : (
              <>
                <p style={{ fontWeight: 800, margin: "12px 0 6px" }}>Escoge una cuenta (demo)</p>
                {error && <p className="sub">No hay conexión con el backend: {error}</p>}
                {perfiles.map((p) => (
                  <button key={p.id} className="perfil" onClick={() => onEntrar(p)}>
                    <span><b>{p.nombre}</b><br /><span className="sub" style={{ fontSize: 12.5 }}>{ROL[p.rol]}{p.rol === "cuidador" ? ` · ${CANAL[p.canal] ?? p.canal}` : ""} · {ENT[p.entidad_id] ?? p.entidad_id}</span></span>
                    <span className="etiqueta roja">Entrar</span>
                  </button>
                ))}
              </>
            )}
          </div>
        </div>
      </section>
      <div className="cifras-inst">
        <div><b>5.773</b><span>servidores entrenados en 2026</span></div>
        <div><b>116</b><span>sesiones de entrenamiento</span></div>
        <div><b>1.621</b><span>listos para certificarse</span></div>
      </div>
      <p className="sub" style={{ maxWidth: 1140, margin: "8px auto 0", padding: "0 16px", fontSize: 11.5 }}>Fuente: tablero público de Cuidadores de la Confianza, corte 11/26.</p>
      <div style={{ flex: 1 }} />
      <Pie />
    </div>
  );
}
