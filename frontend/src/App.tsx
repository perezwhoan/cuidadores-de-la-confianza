import { useCallback, useEffect, useState } from "react";
import { api, getPerfil, setPerfil, type Perfil, type Yo } from "./api";
import { Barra, Cargando, Falla, Pie } from "./componentes";
import { Entrar } from "./vistas/Entrar";
import { Inicio, Trayectoria, Embajadores } from "./vistas/Cuidador";
import { Practica, Repaso } from "./vistas/Practica";
import { Guias, Ayuda, Reporte } from "./vistas/Apoyo";
import { PanelEntidad, PanelDistrito } from "./vistas/Paneles";
import { Reto, RUTAS_RETO } from "./vistas/Reto";
import { Conversacion } from "./vistas/Conversacion";
import { Bienestar, VISTAS_BIENESTAR } from "./vistas/Bienestar";
import { Malla, RUTA_MALLA } from "./vistas/Malla";
import { BuscarVista } from "./vistas/Buscador";
import { Amador, RUTA_AMADOR } from "./vistas/Amador";

// Navegación por hash: #/inicio, #/practica, #/guias/C3-1.1, #/entidad, #/distrito …
function useRuta(): [string[], (r: string) => void] {
  const leer = () => (window.location.hash.replace(/^#\/?/, "") || "inicio").split("/");
  const [ruta, setRuta] = useState<string[]>(leer());
  useEffect(() => {
    const f = () => { setRuta(leer()); window.scrollTo(0, 0); };
    window.addEventListener("hashchange", f);
    return () => window.removeEventListener("hashchange", f);
  }, []);
  return [ruta, (r: string) => { window.location.hash = `/${r}`; }];
}

export default function App() {
  const [ruta, ir] = useRuta();
  const [perfil, setP] = useState(getPerfil());
  const [yo, setYo] = useState<Yo | null>(null);
  const [error, setError] = useState("");

  const cargarYo = useCallback(() => {
    if (!getPerfil()) return;
    api<Yo>("/yo").then(setYo).catch((e) => setError(e.message));
  }, []);

  useEffect(() => { setYo(null); setError(""); cargarYo(); }, [perfil, cargarYo]);

  const entrar = (p: Perfil) => {
    setPerfil(p.id);
    setP(p.id);
    ir(p.rol === "secretaria" ? "distrito" : p.rol === "enlace" ? "entidad" : "inicio");
  };
  const salir = () => { setPerfil(""); setP(""); setYo(null); ir("inicio"); };

  if (!perfil) return <Entrar onEntrar={entrar} />;

  const [vista, param] = ruta;
  const panel = yo && (yo.rol === "secretaria" || yo.rol === "enlace");
  const sub = yo ? `${yo.nombre} · ${yo.entidad?.nombre ?? ""}` : "";
  let cuerpo;
  if (error) cuerpo = <Falla msg={`${error}. ¿Está corriendo el backend en el puerto 8000?`} />;
  else if (!yo) cuerpo = <Cargando />;
  else if (RUTAS_RETO.includes(vista)) cuerpo = <Reto vista={vista} param={param} yo={yo} ir={ir} alCambiar={cargarYo} />;
  else if (yo.rol === "secretaria" && vista !== "entidad") cuerpo = <PanelDistrito ir={ir} />;
  else if (vista === "entidad" || yo.rol === "enlace") cuerpo = <PanelEntidad entidadId={param ?? yo.entidad?.id ?? ""} yo={yo} ir={ir} />;
  else if (vista === "buscar") cuerpo = <BuscarVista ir={ir} param={param} />;
  else if (vista === RUTA_AMADOR) cuerpo = <Amador ir={ir} />;
  else if (vista === "practica") cuerpo = <Practica ir={ir} habilidad={param} alTerminar={cargarYo} />;
  else if (vista === "conversa") cuerpo = <Conversacion ir={ir} habilidad={param} alTerminar={cargarYo} />;
  else if (vista === "repaso") cuerpo = <Repaso ir={ir} alTerminar={cargarYo} />;
  else if (vista === "guias") cuerpo = <Guias ir={ir} casoId={param} />;
  else if (vista === "ayuda") cuerpo = <Ayuda ir={ir} />;
  else if (vista === "reporte") cuerpo = <Reporte ir={ir} alTerminar={cargarYo} />;
  else if (vista === "embajadores") cuerpo = <Embajadores ir={ir} />;
  else if (vista === "trayectoria") cuerpo = <Trayectoria ir={ir} yo={yo} />;
  else if (vista === RUTA_MALLA) cuerpo = <Malla ir={ir} />;
  else if (VISTAS_BIENESTAR.includes(vista)) cuerpo = <Bienestar vista={vista} param={param} ir={ir} />;
  else cuerpo = <Inicio yo={yo} ir={ir} />;

  return (
    <div className="app">
      <Barra sub={sub} perfil={yo?.nombre.split(" ")[0]} onSalir={salir} />
      <main className={`contenido ${panel ? "ancho" : ""}`}>{cuerpo}</main>
      <Pie />
    </div>
  );
}
