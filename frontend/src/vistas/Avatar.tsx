// Avatar del cuidador: un personaje propio, dibujado en SVG por código (sin imágenes de terceros).
// Los accesorios se desbloquean con puntos, racha e insignias; la elección se guarda en el backend.
import { useEffect, useMemo, useState } from "react";
import { getPerfil } from "../api";
import { accesoriosVistos, getAvatar, guardarAvatar, marcarVistos, type AvatarData } from "../api_bienestar";
import { Cargando, Falla, Progreso, Volver } from "../componentes";
import "../estilos_bienestar.css";
import "../estilos_amador.css";

const ROJO = "#E4032F", ROJO_OSC = "#B8022A", AMARILLO = "#FAB62D", NEGRO = "#202729", VERDE = "#01B973";

/** Amador, el embajador: el mismo personaje con todo desbloqueado (más el corazón, que es solo suyo).
 *  Los audífonos no van porque comparten la cabeza con la gorra. */
export const AMADOR = { color: AMARILLO, accesorios: ["capa", "chaqueta", "gafas", "gorra", "medalla", "megafono", "corazon"] };

/** Amador dibujado con el mismo sistema del avatar. */
export function AmadorSVG({ tam = 120, animado = true }: { tam?: number; animado?: boolean }) {
  return <AvatarSVG color={AMADOR.color} accesorios={AMADOR.accesorios} tam={tam} animado={animado} titulo="Amador, el embajador" />;
}

/** «Vas 3 de 7 hacia Amador»: cuánto le falta al avatar del cuidador para verse como Amador. */
export function textoHaciaAmador(desbloqueados: number, total: number) {
  return desbloqueados >= total ? "¡Ya eres Amador!" : `Vas ${desbloqueados} de ${total} hacia Amador`;
}

/** El personaje. `color` es el hex del cuerpo; `accesorios`, los códigos puestos. */
export function AvatarSVG({ color, accesorios, tam = 120, animado = true, titulo }: {
  color: string; accesorios: string[]; tam?: number; animado?: boolean; titulo?: string;
}) {
  const a = new Set(accesorios);
  const uid = useMemo(() => Math.random().toString(36).slice(2, 8), []);
  const manga = a.has("chaqueta") ? ROJO : color;
  return (
    <svg viewBox="-12 -6 144 150" width={tam} height={tam * 150 / 144} role="img"
      aria-label={titulo ?? `Tu avatar${accesorios.length ? ` con ${accesorios.length} accesorio${accesorios.length > 1 ? "s" : ""}` : ""}`}
      className={`av-svg ${animado ? "av-vivo" : ""}`}>
      <defs>
        <clipPath id={`cuerpo-${uid}`}><rect x="24" y="20" width="72" height="106" rx="36" /></clipPath>
      </defs>
      <g className="av-todo">
        {/* capa: detrás de todo */}
        {a.has("capa") && <path d="M32 64 L6 132 Q60 144 114 132 L88 64 Z" fill={ROJO_OSC} stroke={NEGRO} strokeWidth="3" strokeLinejoin="round" />}
        {/* sombra negra de sticker (como los botones de la marca) */}
        <rect x="28" y="24" width="72" height="106" rx="36" fill={NEGRO} />
        {/* brazos */}
        <ellipse cx="22" cy="90" rx="9" ry="14" transform="rotate(18 22 90)" fill={manga} stroke={NEGRO} strokeWidth="3" />
        <ellipse cx="98" cy="90" rx="9" ry="14" transform={`rotate(${a.has("megafono") ? -40 : -18} 98 90)`} fill={manga} stroke={NEGRO} strokeWidth="3" />
        {/* cuerpo */}
        <rect x="24" y="20" width="72" height="106" rx="36" fill={color} stroke={NEGRO} strokeWidth="3" />
        <ellipse cx="60" cy="104" rx="22" ry="16" fill="#fff" opacity=".28" />
        {/* chaqueta de Cuidador: roja con cinta reflectiva amarilla */}
        {a.has("chaqueta") && (
          <g clipPath={`url(#cuerpo-${uid})`}>
            <rect x="20" y="86" width="80" height="44" fill={ROJO} />
            <rect x="20" y="104" width="80" height="6" fill={AMARILLO} />
            <path d="M44 86 L60 100 L76 86" fill="none" stroke="#fff" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
            <line x1="60" y1="100" x2="60" y2="130" stroke={ROJO_OSC} strokeWidth="2" />
          </g>
        )}
        {a.has("chaqueta") && <rect x="24" y="20" width="72" height="106" rx="36" fill="none" stroke={NEGRO} strokeWidth="3" />}
        {/* pies */}
        <ellipse cx="46" cy="130" rx="11" ry="6" fill={NEGRO} />
        <ellipse cx="74" cy="130" rx="11" ry="6" fill={NEGRO} />
        {/* cara */}
        <g className="av-ojos">
          <ellipse cx="47" cy="58" rx="9" ry="10" fill="#fff" stroke={NEGRO} strokeWidth="2.5" />
          <ellipse cx="73" cy="58" rx="9" ry="10" fill="#fff" stroke={NEGRO} strokeWidth="2.5" />
          <circle cx="48.5" cy="60" r="4.5" fill={NEGRO} />
          <circle cx="74.5" cy="60" r="4.5" fill={NEGRO} />
          <circle cx="50" cy="58" r="1.4" fill="#fff" />
          <circle cx="76" cy="58" r="1.4" fill="#fff" />
        </g>
        <circle cx="36" cy="74" r="5" fill={ROJO} opacity=".25" />
        <circle cx="84" cy="74" r="5" fill={ROJO} opacity=".25" />
        <path d="M51 76 Q60 84 69 76" fill="none" stroke={NEGRO} strokeWidth="3" strokeLinecap="round" />
        {/* gafas */}
        {a.has("gafas") && (
          <g fill="#fff" fillOpacity=".18" stroke={NEGRO} strokeWidth="3">
            <circle cx="47" cy="58" r="13" /><circle cx="73" cy="58" r="13" />
            <path d="M58 57 Q60 54 62 57" fill="none" />
          </g>
        )}
        {/* gorra del equipo */}
        {a.has("gorra") && (
          <g stroke={NEGRO} strokeWidth="3" strokeLinejoin="round">
            <path d="M28 40 Q28 12 60 12 Q92 12 92 40 Z" fill={ROJO} />
            <path d="M24 40 Q60 32 104 40 Q100 47 88 47 L28 46 Q22 45 24 40 Z" fill={ROJO_OSC} />
            <circle cx="60" cy="12" r="4" fill={AMARILLO} />
          </g>
        )}
        {/* audífonos de escucha (canal telefónico) */}
        {a.has("audifonos") && (
          <g stroke={NEGRO} strokeWidth="3">
            <path d="M20 58 Q20 10 60 10 Q100 10 100 58" fill="none" strokeWidth="6" strokeLinecap="round" />
            <rect x="11" y="48" width="16" height="26" rx="7" fill={NEGRO} />
            <rect x="93" y="48" width="16" height="26" rx="7" fill={NEGRO} />
            <rect x="15" y="53" width="8" height="16" rx="4" fill={ROJO} stroke="none" />
            <rect x="97" y="53" width="8" height="16" rx="4" fill={ROJO} stroke="none" />
            <path d="M18 74 Q22 90 42 88" fill="none" strokeWidth="2.5" strokeLinecap="round" />
            <circle cx="43" cy="88" r="3.5" fill={NEGRO} />
          </g>
        )}
        {/* corazón: Amador «le pone amor» (no se desbloquea: es la meta) */}
        {a.has("corazon") && (
          <path d="M78 101 C70 95 68 90 72 87 C75 85 78 87 78 89 C78 87 81 85 84 87 C88 90 86 95 78 101 Z"
            fill="#fff" stroke={NEGRO} strokeWidth="2" strokeLinejoin="round" />
        )}
        {/* medalla de constancia */}
        {a.has("medalla") && (
          <g stroke={NEGRO} strokeWidth="2">
            <path d="M33 88 L39 104 L45 88 Z" fill={AMARILLO} />
            <circle cx="39" cy="108" r="8" fill={VERDE} strokeWidth="2.5" />
            <path d="M39 103.5 L40.6 106.8 L44 107.2 L41.5 109.5 L42.2 112.8 L39 111.2 L35.8 112.8 L36.5 109.5 L34 107.2 L37.4 106.8 Z" fill="#fff" stroke="none" />
          </g>
        )}
        {/* megáfono de embajador */}
        {a.has("megafono") && (
          <g stroke={NEGRO} strokeWidth="3" strokeLinejoin="round">
            <path d="M100 76 L122 56 L130 74 L106 86 Z" fill={AMARILLO} />
            <rect x="96" y="78" width="10" height="12" rx="3" transform="rotate(-28 101 84)" fill={NEGRO} />
            <path d="M126 50 L131 44 M132 62 L139 60" fill="none" strokeWidth="2.5" strokeLinecap="round" className="av-sonido" />
          </g>
        )}
      </g>
    </svg>
  );
}

/** Lee el avatar una vez y avisa si hay accesorios nuevos sin ver. */
function useAvatar() {
  const [d, setD] = useState<AvatarData | null>(null);
  const [error, setError] = useState("");
  const [vistos] = useState(() => accesoriosVistos(getPerfil()));   // lo visto al llegar a la pantalla
  useEffect(() => { getAvatar().then(setD).catch((e) => setError(e.message)); }, []);
  const nuevos = useMemo(() => (d ? d.catalogo.filter((x) => x.desbloqueado && x.codigo !== "gorra" && !vistos.has(x.codigo)) : []), [d, vistos]);
  return { d, setD, error, nuevos };
}

/** En el inicio: el personaje flota a la derecha del saludo; tocándolo se personaliza. */
export function AvatarSaludo({ ir }: { ir: (r: string) => void }) {
  const { d, nuevos } = useAvatar();
  if (!d) return <div className="av-saludo" aria-hidden="true" />;
  return (
    <button className="av-saludo" onClick={() => ir("avatar")} aria-label={`Personaliza tu avatar${nuevos.length ? `: tienes ${nuevos.length} accesorio nuevo` : ""}`}>
      <AvatarSVG color={d.colores[d.color]} accesorios={d.accesorios} tam={88} />
      {nuevos.length > 0 ? <span className="av-nuevo">¡{nuevos.length} nuevo{nuevos.length > 1 ? "s" : ""}!</span>
        : <span className="av-editar">Personalizar</span>}
    </button>
  );
}

/** En el pasaporte: el personaje junto al nombre. */
export function AvatarPasaporte() {
  const { d } = useAvatar();
  if (!d) return null;
  return (
    <div className="av-pasaporte">
      <AvatarSVG color={d.colores[d.color]} accesorios={d.accesorios} tam={64} animado={false} />
      <span>{d.desbloqueados} de {d.total} accesorios</span>
      <span>{textoHaciaAmador(d.desbloqueados, d.total)}</span>
    </div>
  );
}

/** Vista #/avatar: elegir color y accesorios. */
export function AvatarVista({ ir }: { ir: (r: string) => void }) {
  const { d, setD, error, nuevos } = useAvatar();
  const [color, setColor] = useState("");
  const [puestos, setPuestos] = useState<string[]>([]);
  const [guardando, setGuardando] = useState(false);
  const [msg, setMsg] = useState("");
  const [fallo, setFallo] = useState("");
  const [recien, setRecien] = useState<string>("");

  useEffect(() => { if (d) { setColor(d.color); setPuestos(d.accesorios); } }, [d]);
  // al entrar, lo nuevo queda visto (el resaltado sigue mientras estás aquí)
  useEffect(() => { if (d) marcarVistos(getPerfil(), d.catalogo.filter((x) => x.desbloqueado).map((x) => x.codigo)); }, [d]);

  if (error) return <Falla msg={error} />;
  if (!d || !color) return <Cargando />;
  const nuevosSet = new Set(nuevos.map((x) => x.codigo));
  const cambio = color !== d.color || puestos.join() !== d.accesorios.join();

  const alternar = (cod: string) => {
    setMsg(""); setFallo("");
    if (puestos.includes(cod)) { setPuestos(puestos.filter((x) => x !== cod)); return; }
    const cabeza = d.grupo_cabeza.includes(cod);
    setPuestos([...puestos.filter((x) => !(cabeza && d.grupo_cabeza.includes(x))), cod]);
    setRecien(cod);
  };
  const guardar = async () => {
    setGuardando(true); setFallo("");
    try { const n = await guardarAvatar(color, puestos); setD(n); setMsg("¡Listo! Así te verás en tu inicio y en tu pasaporte."); }
    catch (e) { setFallo((e as Error).message); }
    setGuardando(false);
  };
  const libres = d.catalogo.filter((x) => x.desbloqueado).length;

  return (
    <>
      <Volver onClick={() => ir("inicio")} />
      <p className="titulo-grande">Tu avatar</p>
      <p className="sub">Tu personaje de Cuidador. Practicar, mantener la racha y ganar insignias le desbloquea accesorios.</p>

      <div className="tarjeta av-escenario">
        <div key={recien} className="av-grande"><AvatarSVG color={d.colores[color]} accesorios={puestos} tam={170} /></div>
        <div className="av-colores" role="radiogroup" aria-label="Color del personaje">
          {Object.entries(d.colores).map(([cod, hex]) => (
            <button key={cod} role="radio" aria-checked={color === cod} aria-label={cod}
              className={`av-color ${color === cod ? "activo" : ""}`} style={{ background: hex }}
              onClick={() => { setColor(cod); setMsg(""); }} />
          ))}
        </div>
      </div>

      <button className="tarjeta av-hacia-amador" onClick={() => ir("amador")}>
        <span className="av-hacia-amador-fig" aria-hidden="true"><AmadorSVG tam={56} animado={false} /></span>
        <span className="av-hacia-amador-txt">
          <b>{textoHaciaAmador(libres, d.total)}</b>
          <span>Amador, el embajador, es este mismo personaje con todo desbloqueado. Cada accesorio te acerca. Toca para hablar con él.</span>
          <Progreso valor={(libres / d.total) * 100} color="amarillo" />
        </span>
      </button>

      <div className="tarjeta">
        <div className="fila entre"><h3>Accesorios</h3><span className="sub">{libres} de {d.total}</span></div>
        <Progreso valor={(libres / d.total) * 100} />
        <div className="av-grilla">
          {d.catalogo.map((x) => {
            const puesto = puestos.includes(x.codigo);
            return (
              <button key={x.codigo} className={`av-item ${puesto ? "puesto" : ""} ${x.desbloqueado ? "" : "bloqueado"} ${nuevosSet.has(x.codigo) ? "es-nuevo" : ""}`}
                disabled={!x.desbloqueado} aria-pressed={x.desbloqueado ? puesto : undefined} onClick={() => alternar(x.codigo)}>
                <span className="av-mini" aria-hidden="true">
                  <AvatarSVG color={x.desbloqueado ? d.colores[color] : "#d9d9de"} accesorios={[x.codigo]} tam={58} animado={false} />
                  {!x.desbloqueado && <span className="av-candado">🔒</span>}
                </span>
                <b>{x.nombre}</b>
                {x.desbloqueado
                  ? <span className="av-estado">{puesto ? "Puesto ✓" : nuevosSet.has(x.codigo) ? "¡Nuevo! Pruébatelo" : "Toca para ponerlo"}</span>
                  : <><span className="av-estado">{x.como}</span>{x.progreso > 0 && <span className="av-prog"><span style={{ width: `${x.progreso * 100}%` }} /></span>}{x.detalle_progreso && <span className="av-estado">{x.detalle_progreso}</span>}</>}
              </button>
            );
          })}
        </div>
        <p className="sub" style={{ fontSize: 12.5 }}>La gorra y los audífonos van en la cabeza: uno a la vez.</p>
      </div>

      {fallo && <Falla msg={fallo} />}
      {msg && <div className="aviso av-ok" role="status">{msg}</div>}
      <div className="grilla" style={{ marginTop: 12 }}>
        <button className="btn claro" onClick={() => ir("practica")}>Ganar más</button>
        <button className="btn" disabled={!cambio || guardando} onClick={guardar}>{guardando ? "Guardando…" : "Guardar"}</button>
      </div>
    </>
  );
}
