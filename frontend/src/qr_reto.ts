// Generador de códigos QR sin librerías (modo byte, corrección M, versiones 1 a 10).
// Sigue la norma ISO/IEC 18004 con el método de Nayuki. Sirve para la asistencia: el QR
// lleva el enlace con el código de la sesión y el celular lo abre con la cámara.

const ECC_POR_BLOQUE = [-1, 10, 16, 26, 18, 24, 16, 18, 22, 22, 26];  // nivel M
const BLOQUES = [-1, 1, 1, 1, 2, 2, 4, 4, 4, 5, 5];                    // nivel M

function modulosDatos(v: number): number {
  let r = (16 * v + 128) * v + 64;
  if (v >= 2) {
    const n = Math.floor(v / 7) + 2;
    r -= (25 * n - 10) * n - 55;
    if (v >= 7) r -= 36;
  }
  return r;
}
const palabrasDatos = (v: number) => Math.floor(modulosDatos(v) / 8) - ECC_POR_BLOQUE[v] * BLOQUES[v];

function mult(x: number, y: number): number {
  let z = 0;
  for (let i = 7; i >= 0; i--) {
    z = (z << 1) ^ ((z >>> 7) * 0x11d);
    z ^= ((y >>> i) & 1) * x;
  }
  return z;
}
function divisor(grado: number): number[] {
  const r = new Array<number>(grado).fill(0);
  r[grado - 1] = 1;
  let raiz = 1;
  for (let i = 0; i < grado; i++) {
    for (let j = 0; j < grado; j++) {
      r[j] = mult(r[j], raiz);
      if (j + 1 < grado) r[j] ^= r[j + 1];
    }
    raiz = mult(raiz, 0x02);
  }
  return r;
}
function residuo(datos: number[], div: number[]): number[] {
  const r = new Array<number>(div.length).fill(0);
  for (const b of datos) {
    const f = b ^ (r.shift() as number);
    r.push(0);
    div.forEach((c, i) => { r[i] ^= mult(c, f); });
  }
  return r;
}

export function matrizQR(texto: string): boolean[][] {
  const bytes = Array.from(new TextEncoder().encode(texto));
  let v = 1;
  for (; v <= 10; v++) {
    const ccBits = v <= 9 ? 8 : 16;
    if (4 + ccBits + bytes.length * 8 <= palabrasDatos(v) * 8) break;
  }
  if (v > 10) throw new Error("Texto demasiado largo para el QR");
  const tam = v * 4 + 17;

  // 1. bits de datos
  const bits: number[] = [];
  const poner = (val: number, n: number) => { for (let i = n - 1; i >= 0; i--) bits.push((val >>> i) & 1); };
  poner(0b0100, 4);
  poner(bytes.length, v <= 9 ? 8 : 16);
  bytes.forEach((b) => poner(b, 8));
  const cap = palabrasDatos(v) * 8;
  poner(0, Math.min(4, cap - bits.length));
  poner(0, (8 - (bits.length % 8)) % 8);
  for (let pad = 0xec; bits.length < cap; pad ^= 0xec ^ 0x11) poner(pad, 8);
  const datos: number[] = [];
  for (let i = 0; i < bits.length; i += 8) datos.push(parseInt(bits.slice(i, i + 8).join(""), 2));

  // 2. corrección de errores e intercalado
  const nb = BLOQUES[v], ecc = ECC_POR_BLOQUE[v];
  const crudas = Math.floor(modulosDatos(v) / 8);
  const cortos = nb - (crudas % nb);
  const largoCorto = Math.floor(crudas / nb);
  const div = divisor(ecc);
  const bloques: number[][] = [];
  for (let i = 0, k = 0; i < nb; i++) {
    const d = datos.slice(k, k + largoCorto - ecc + (i < cortos ? 0 : 1));
    k += d.length;
    const e = residuo(d, div);
    if (i < cortos) d.push(0);
    bloques.push(d.concat(e));
  }
  const final: number[] = [];
  for (let i = 0; i < bloques[0].length; i++) {
    bloques.forEach((b, j) => { if (i !== largoCorto - ecc || j >= cortos) final.push(b[i]); });
  }

  // 3. patrones fijos
  const m: boolean[][] = Array.from({ length: tam }, () => new Array<boolean>(tam).fill(false));
  const fijo: boolean[][] = Array.from({ length: tam }, () => new Array<boolean>(tam).fill(false));
  const fija = (x: number, y: number, oscuro: boolean) => { m[y][x] = oscuro; fijo[y][x] = true; };
  for (let i = 0; i < tam; i++) { fija(6, i, i % 2 === 0); fija(i, 6, i % 2 === 0); }
  const buscador = (x: number, y: number) => {
    for (let dy = -4; dy <= 4; dy++) for (let dx = -4; dx <= 4; dx++) {
      const d = Math.max(Math.abs(dx), Math.abs(dy)), xx = x + dx, yy = y + dy;
      if (xx >= 0 && xx < tam && yy >= 0 && yy < tam) fija(xx, yy, d !== 2 && d !== 4);
    }
  };
  buscador(3, 3); buscador(tam - 4, 3); buscador(3, tam - 4);
  if (v > 1) {
    const n = Math.floor(v / 7) + 2;
    const paso = Math.ceil((v * 4 + 4) / (n * 2 - 2)) * 2;
    const pos = [6];
    for (let p = tam - 7; pos.length < n; p -= paso) pos.splice(1, 0, p);
    pos.forEach((px, i) => pos.forEach((py, j) => {
      if ((i === 0 && j === 0) || (i === 0 && j === n - 1) || (i === n - 1 && j === 0)) return;
      for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) fija(px + dx, py + dy, Math.max(Math.abs(dx), Math.abs(dy)) !== 1);
    }));
  }
  const formato = (mascara: number) => {
    const d = (0 << 3) | mascara;   // nivel M = 00
    let r = d;
    for (let i = 0; i < 10; i++) r = (r << 1) ^ ((r >>> 9) * 0x537);
    const b = ((d << 10) | r) ^ 0x5412;
    const bit = (i: number) => ((b >>> i) & 1) === 1;
    for (let i = 0; i <= 5; i++) fija(8, i, bit(i));
    fija(8, 7, bit(6)); fija(8, 8, bit(7)); fija(7, 8, bit(8));
    for (let i = 9; i < 15; i++) fija(14 - i, 8, bit(i));
    for (let i = 0; i < 8; i++) fija(tam - 1 - i, 8, bit(i));
    for (let i = 8; i < 15; i++) fija(8, tam - 15 + i, bit(i));
    fija(8, tam - 8, true);
  };
  formato(0);
  if (v >= 7) {
    let r = v;
    for (let i = 0; i < 12; i++) r = (r << 1) ^ ((r >>> 11) * 0x1f25);
    const b = (v << 12) | r;
    for (let i = 0; i < 18; i++) {
      const bit = ((b >>> i) & 1) === 1, a = tam - 11 + (i % 3), c = Math.floor(i / 3);
      fija(a, c, bit); fija(c, a, bit);
    }
  }

  // 4. los datos en zigzag
  let i = 0;
  for (let der = tam - 1; der >= 1; der -= 2) {
    if (der === 6) der = 5;
    for (let vert = 0; vert < tam; vert++) for (let j = 0; j < 2; j++) {
      const x = der - j, arriba = ((der + 1) & 2) === 0, y = arriba ? tam - 1 - vert : vert;
      if (!fijo[y][x] && i < final.length * 8) { m[y][x] = ((final[i >>> 3] >>> (7 - (i & 7))) & 1) === 1; i++; }
    }
  }

  // 5. la máscara con menor penalización
  const invierte = (k: number, x: number, y: number) => [
    (x + y) % 2 === 0, y % 2 === 0, x % 3 === 0, (x + y) % 3 === 0,
    (Math.floor(x / 3) + Math.floor(y / 2)) % 2 === 0, ((x * y) % 2) + ((x * y) % 3) === 0,
    (((x * y) % 2) + ((x * y) % 3)) % 2 === 0, (((x + y) % 2) + ((x * y) % 3)) % 2 === 0][k];
  const aplicar = (k: number) => {
    for (let y = 0; y < tam; y++) for (let x = 0; x < tam; x++) if (!fijo[y][x] && invierte(k, x, y)) m[y][x] = !m[y][x];
  };
  let mejor = 0, menor = Infinity;
  for (let k = 0; k < 8; k++) {
    aplicar(k); formato(k);
    const p = penalizacion(m);
    if (p < menor) { menor = p; mejor = k; }
    aplicar(k);   // deshacer (XOR)
  }
  aplicar(mejor); formato(mejor);
  return m;
}

function penalizacion(m: boolean[][]): number {
  const n = m.length;
  let p = 0, oscuros = 0;
  const patron = [true, false, true, true, true, false, true];
  const linea = (get: (k: number) => boolean) => {
    let corrida = 1;
    for (let k = 1; k <= n; k++) {
      if (k < n && get(k) === get(k - 1)) corrida++;
      else { if (corrida >= 5) p += 3 + (corrida - 5); corrida = 1; }
    }
    for (let k = 0; k + 7 <= n; k++) {
      if (!patron.every((b, t) => get(k + t) === b)) continue;
      const blancoAntes = k >= 4 && [1, 2, 3, 4].every((t) => !get(k - t));
      const blancoDespues = k + 11 <= n && [7, 8, 9, 10].every((t) => !get(k + t));
      if (blancoAntes || blancoDespues) p += 40;
    }
  };
  for (let y = 0; y < n; y++) linea((k) => m[y][k]);
  for (let x = 0; x < n; x++) linea((k) => m[k][x]);
  for (let y = 0; y < n - 1; y++) for (let x = 0; x < n - 1; x++) {
    const c = m[y][x];
    if (c === m[y][x + 1] && c === m[y + 1][x] && c === m[y + 1][x + 1]) p += 3;
  }
  m.forEach((fila) => fila.forEach((c) => { if (c) oscuros++; }));
  const total = n * n;
  p += (Math.ceil(Math.abs(oscuros * 20 - total * 10) / total) - 1) * 10;
  return p;
}

// Ruta SVG de los módulos oscuros, con 4 módulos de margen (zona silenciosa).
export function rutaQR(m: boolean[][]): { lado: number; d: string } {
  const borde = 4;
  let d = "";
  m.forEach((fila, y) => fila.forEach((c, x) => { if (c) d += `M${x + borde},${y + borde}h1v1h-1z`; }));
  return { lado: m.length + borde * 2, d };
}
