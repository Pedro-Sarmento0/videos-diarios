// Cenários 3D pintados (primitivas + textura de canvas). Cada local devolve um grupo; a câmera olha para -z.
import * as THREE from "three";
import { NOINK } from "./ink";

export type Local = "cozinha" | "sala" | "quarto" | "porta" | "rua" | "parque" | "quintal" | "praca" | "ponto" | "hospital" | "escola" | "igreja";
export type Clima = "limpo" | "chuva" | "vento";
export type Luz = "dia" | "tarde" | "noite";
export const LUZES: Record<Luz, { ceu: [string, string]; sol: string; solI: number; amb: string; ambI: number; pos: [number, number, number] }> = {
  dia: { ceu: ["#3e7fd2", "#b8d0ec"], sol: "#fff3e0", solI: 2.2, amb: "#cfe0ff", ambI: 1.4, pos: [5, 8, 6] },
  tarde: { ceu: ["#6a4f8c", "#ffd08a"], sol: "#ffab5e", solI: 2.6, amb: "#b9a0d0", ambI: 1.1, pos: [-7, 3.5, 4] },
  noite: { ceu: ["#0d1438", "#38508c"], sol: "#9db4ff", solI: 1.0, amb: "#6070b0", ambI: 1.0, pos: [4, 7, 5] },
};

const mats = new Map<string, THREE.MeshLambertMaterial>();
const mat = (c: string) => mats.get(c) ?? (mats.set(c, new THREE.MeshLambertMaterial({ color: c })), mats.get(c)!);
const add = (g: THREE.Object3D, geo: THREE.BufferGeometry, m: THREE.Material | string, x: number, y: number, z: number) => {
  const o = new THREE.Mesh(geo, typeof m === "string" ? mat(m) : m);
  o.position.set(x, y, z); o.castShadow = true; o.receiveShadow = true; g.add(o);
  return o;
};
const box = (g: THREE.Object3D, w: number, h: number, d: number, c: THREE.Material | string, x: number, y: number, z: number) =>
  add(g, new THREE.BoxGeometry(w, h, d), c, x, y, z);
const cyl = (g: THREE.Object3D, r0: number, r1: number, h: number, c: string, x: number, y: number, z: number) =>
  add(g, new THREE.CylinderGeometry(r0, r1, h, 20), c, x, y, z);
const ball = (g: THREE.Object3D, r: number, c: string, x: number, y: number, z: number) => add(g, new THREE.SphereGeometry(r, 18, 12), c, x, y, z);

export const tex = (w: number, h: number, draw: (g: CanvasRenderingContext2D) => void) => {
  const cv = document.createElement("canvas"); cv.width = w; cv.height = h;
  draw(cv.getContext("2d")!);
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  return t;
};
export const ceu = (l: Luz) => tex(64, 512, (g) => {
  const gr = g.createLinearGradient(0, 0, 0, 512);
  gr.addColorStop(0, LUZES[l].ceu[0]); gr.addColorStop(0.62, LUZES[l].ceu[1]);
  g.fillStyle = gr; g.fillRect(0, 0, 64, 512);
});
/** piso/parede com variação pintada */
const pintado = (base: string, linha: string, passoX: number, passoY: number, rx: number, ry: number) => {
  const t = tex(256, 256, (g) => {
    g.fillStyle = base; g.fillRect(0, 0, 256, 256);
    for (let i = 0; i < 90; i++) { g.fillStyle = i % 2 ? "rgba(255,255,255,.05)" : "rgba(60,30,40,.05)"; g.fillRect((i * 97) % 256, (i * 53) % 256, 30, 14); }
    g.strokeStyle = linha; g.lineWidth = 4;
    if (passoX) for (let x = 0; x <= 256; x += passoX) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, 256); g.stroke(); }
    if (passoY) for (let y = 0; y <= 256; y += passoY) { g.beginPath(); g.moveTo(0, y); g.lineTo(256, y); g.stroke(); }
  });
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rx, ry);
  return new THREE.MeshLambertMaterial({ map: t });
};

const janela = (g: THREE.Object3D, x: number, y: number, z: number, l: Luz, w = 1.3, h = 1.4) => {
  add(g, new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: ceu(l) }), x, y, z + 0.02);
  for (const [bw, bh, bx, by] of [[w + 0.16, 0.09, 0, h / 2], [w + 0.3, 0.12, 0, -h / 2], [0.09, h, -w / 2, 0], [0.09, h, w / 2, 0], [0.05, h, 0, 0], [w, 0.05, 0, 0]])
    box(g, bw, bh, 0.12, "#f3ead2", x + bx, y + by, z + 0.05);
};
const quadro = (g: THREE.Object3D, x: number, y: number, z: number, c: string) => { box(g, 0.62, 0.78, 0.06, "#6b4630", x, y, z); box(g, 0.48, 0.64, 0.02, c, x, y, z + 0.05); };
const porta = (g: THREE.Object3D, x: number, z: number, c = "#8a5a3c") => {
  box(g, 1.36, 2.62, 0.1, "#f3ead2", x, 1.31, z); box(g, 1.14, 2.48, 0.08, c, x, 1.24, z + 0.07); ball(g, 0.06, "#e8c45a", x + 0.4, 1.2, z + 0.15);
};
const planta = (g: THREE.Object3D, x: number, z: number) => {
  cyl(g, 0.22, 0.16, 0.34, "#c4694a", x, 0.17, z);
  for (const [dx, dy, r] of [[0, 0.62, 0.26], [-0.18, 0.5, 0.17], [0.17, 0.52, 0.18]]) ball(g, r, "#4f9a48", x + dx, dy, z);
};
const arvore = (g: THREE.Object3D, x: number, z: number, h: number) => {
  cyl(g, h * 0.035, h * 0.06, h * 0.5, "#8a5a3c", x, h * 0.25, z);
  for (const [dx, dy, r, c] of [[0, 0.72, 0.25, "#62ae4c"], [-0.17, 0.6, 0.18, "#56a447"], [0.17, 0.62, 0.19, "#72b853"]] as const) ball(g, r * h, c, x + dx * h, dy * h, z);
};
const casa = (g: THREE.Object3D, x: number, z: number, w: number, h: number, parede: string, telhado: string, l: Luz) => {
  box(g, w, h, 1.4, parede, x, h / 2, z);
  const t = new THREE.Shape([new THREE.Vector2(-w / 2 - 0.25, 0), new THREE.Vector2(w / 2 + 0.25, 0), new THREE.Vector2(0, w * 0.4)]);
  add(g, new THREE.ExtrudeGeometry(t, { depth: 1.7, bevelEnabled: false }), telhado, x, h, z - 0.85);
  porta(g, x, z + 0.72);
  for (const s of [-1, 1]) janela(g, x + s * w * 0.31, 1.55, z + 0.7, l === "dia" ? "tarde" : l, w * 0.2, 0.75);
};

// ---------------- peças de casa brasileira e de bairro ----------------
type G = THREE.Object3D;
/** faz um objeto se mexer: fn recebe o tempo da cena em segundos */
const anima = (o: G, fn: (s: number) => void) => { o.userData.anim = fn; fn(0); };
const grupo = (g: G, x = 0, y = 0, z = 0) => { const o = new THREE.Group(); o.position.set(x, y, z); g.add(o); return o; };
/** sem contorno de tinta nem sombra: chuva, folhas, nuvens, pássaros, luz */
const leve = (g: G, geo: THREE.BufferGeometry, c: string, x: number, y: number, z: number, op = 1) => {
  const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: c, transparent: op < 1, opacity: op, side: THREE.DoubleSide, depthWrite: op === 1 }));
  m.position.set(x, y, z); m.layers.set(NOINK); g.add(m);
  return m;
};
const pintura = (g: G, w: number, h: number, x: number, y: number, z: number, cw: number, ch: number, draw: (c: CanvasRenderingContext2D) => void) =>
  add(g, new THREE.PlaneGeometry(w, h), new THREE.MeshLambertMaterial({ map: tex(cw, ch, draw) }), x, y, z);
const placa = (g: G, texto: string, x: number, y: number, z: number, w: number, h: number, fundo: string, cor: string) =>
  pintura(g, w, h, x, y, z, 512, Math.round((512 * h) / w), (c) => {
    c.fillStyle = fundo; c.fillRect(0, 0, c.canvas.width, c.canvas.height);
    c.fillStyle = cor; c.textAlign = "center"; c.textBaseline = "middle"; c.font = `bold ${c.canvas.height * 0.55}px sans-serif`;
    c.fillText(texto, 256, c.canvas.height / 2, 480);
  });
const azulejo = (g: G, w: number, h: number, x: number, y: number, z: number) =>
  pintura(g, w, h, x, y, z, 512, Math.round((512 * h) / w), (c) => {
    const n = 64;
    c.fillStyle = "#f4f1e8"; c.fillRect(0, 0, c.canvas.width, c.canvas.height);
    for (let i = 0; i < c.canvas.width; i += n) for (let j = 0; j < c.canvas.height; j += n) {
      c.strokeStyle = "#c9c2ae"; c.lineWidth = 3; c.strokeRect(i, j, n, n);
      c.fillStyle = "#3f78b5"; c.beginPath(); c.arc(i + n / 2, j + n / 2, 7, 0, 7); c.fill();
      for (const [a, b] of [[0, 0], [n, 0], [0, n], [n, n]]) { c.beginPath(); c.arc(i + a, j + b, 13, 0, 7); c.fill(); }
    }
  });
const cortina = (g: G, x: number, y: number, z: number, w: number, h: number, cor: string, s0: number) => {
  box(g, w + 0.5, 0.05, 0.06, "#6b4630", x, y + h / 2 + 0.12, z + 0.16);
  for (const s of [-1, 1]) {
    const o = grupo(g, x + s * (w / 2 + 0.06), y + h / 2 + 0.1, z + 0.17);
    for (let i = 0; i < 4; i++) cyl(o, 0.05, 0.075, h + 0.15, cor, s * i * 0.085, -(h + 0.15) / 2, (i % 2) * 0.03);
    anima(o, (t) => { o.rotation.z = s * 0.025 * Math.sin(t * 1.4 + s + s0); });
  }
};
const relogio = (g: G, x: number, y: number, z: number) => {
  const a = cyl(g, 0.24, 0.24, 0.06, "#8c3b4a", x, y, z); a.rotation.x = Math.PI / 2;
  const b = cyl(g, 0.2, 0.2, 0.02, "#fffaf0", x, y, z + 0.04); b.rotation.x = Math.PI / 2;
  const p = grupo(g, x, y, z + 0.07); box(p, 0.02, 0.15, 0.01, "#221f2e", 0, 0.07, 0); box(g, 0.1, 0.02, 0.01, "#221f2e", x + 0.05, y, z + 0.07);
  anima(p, (t) => { p.rotation.z = -Math.floor(t) * (Math.PI / 30); });
};
const gato = (g: G, x: number, y: number, z: number, c = "#e8a24a") => {
  const o = grupo(g, x, y, z);
  const corpo = ball(o, 0.15, c, 0, 0.14, 0); corpo.scale.set(1.1, 1, 0.9);
  ball(o, 0.11, c, 0.02, 0.36, 0.05);
  for (const s of [-1, 1]) { add(o, new THREE.ConeGeometry(0.04, 0.09, 4), c, 0.02 + s * 0.065, 0.47, 0.05); ball(o, 0.016, "#221f2e", 0.02 + s * 0.04, 0.38, 0.155); }
  const r = grupo(o, -0.15, 0.08, 0); cyl(r, 0.025, 0.03, 0.3, c, -0.04, 0.14, 0).rotation.z = 0.3;
  anima(r, (t) => { r.rotation.z = 0.25 * Math.sin(t * 2.2); });
};
const cachorro = (g: G, x: number, z: number, c = "#c98a4b") => {
  const o = grupo(g, x, 0, z);
  box(o, 0.5, 0.24, 0.22, c, 0, 0.34, 0);
  for (const [dx, dz] of [[-0.18, -0.07], [-0.18, 0.07], [0.18, -0.07], [0.18, 0.07]]) cyl(o, 0.035, 0.03, 0.24, c, dx, 0.12, dz);
  const cab = grupo(o, 0.3, 0.52, 0); ball(cab, 0.14, c, 0, 0, 0); box(cab, 0.14, 0.09, 0.11, "#f3ead2", 0.13, -0.04, 0); ball(cab, 0.03, "#221f2e", 0.21, -0.02, 0);
  for (const s of [-1, 1]) { ball(cab, 0.02, "#221f2e", 0.1, 0.04, s * 0.07); box(cab, 0.07, 0.15, 0.04, "#8a5a34", -0.05, 0.04, s * 0.13); }
  anima(cab, (t) => { cab.rotation.z = 0.12 * Math.sin(t * 1.3); });
  const r = grupo(o, -0.25, 0.42, 0); cyl(r, 0.02, 0.035, 0.26, c, 0, 0.12, 0);
  anima(r, (t) => { r.rotation.z = 0.7 + 0.35 * Math.sin(t * 9); });
};
const passaros = (g: G, y: number, z: number, l: Luz) => {
  if (l === "noite") return;
  for (let i = 0; i < 3; i++) {
    const o = grupo(g, 0, y, z), asas = [-1, 1].map((s) => { const p = grupo(o); leve(p, new THREE.BoxGeometry(0.22, 0.035, 0.02), "#2f2a40", s * 0.11, 0, 0); return p; });
    anima(o, (t) => {
      o.position.set(-4 + ((t * (0.7 + i * 0.12) + i * 2.6) % 8), y + i * 0.35 + 0.1 * Math.sin(t * 2 + i), z);
      asas.forEach((p, k) => { p.rotation.z = (k ? 1 : -1) * 0.55 * Math.sin(t * 9 + i); });
    });
  }
};
const nuvens = (g: G, z: number, l: Luz, clima: Clima) => {
  const cor = clima === "chuva" ? "#8c93a8" : l === "noite" ? "#3b4a80" : l === "tarde" ? "#f6c2a0" : "#ffffff";
  for (let i = 0; i < 6; i++) {
    const o = grupo(g);
    for (const [dx, dy, r] of [[0, 0, 1], [-1, -0.2, 0.7], [1, -0.25, 0.75], [0.4, 0.4, 0.6]]) leve(o, new THREE.CircleGeometry(r, 24), cor, dx, dy, 0);
    anima(o, (t) => { o.position.set(-14 + ((i * 5.3 + t * 0.25) % 28), 7 + (i % 3) * 1.4, z - i * 0.01); });
  }
};
const lua = (g: G, l: Luz, z: number) => {
  if (l !== "noite") return;
  leve(g, new THREE.CircleGeometry(0.7, 32), "#fff6cf", 3, 9, z);
  for (let i = 0; i < 40; i++) { const e = leve(g, new THREE.CircleGeometry(0.045, 8), "#ffffff", ((i * 7.3) % 22) - 11, 5 + ((i * 3.7) % 8), z); anima(e, (t) => e.scale.setScalar(0.7 + 0.45 * Math.abs(Math.sin(t * 1.5 + i)))); }
};
const poste = (g: G, x: number, z: number, l: Luz) => {
  cyl(g, 0.07, 0.11, 4.4, "#9a948c", x, 2.2, z); box(g, 0.9, 0.07, 0.07, "#6b4630", x, 4.2, z);
  ball(g, 0.14, l === "dia" ? "#e9e4d4" : "#ffe29a", x, 3.5, z + 0.12);
  if (l !== "dia") leve(g, new THREE.CircleGeometry(0.42, 24), "#ffd87a", x, 3.5, z + 0.1, 0.25);
};
const fios = (g: G, z: number) => { for (const y of [4.25, 4.45, 3.9]) { const f = box(g, 16, 0.014, 0.014, "#2f2a40", 0, y, z); f.rotation.z = 0.012 * (y - 4.2) * 8; } };
const muro = (g: G, x: number, z: number, w: number, h: number, c: string) => {
  box(g, w, h, 0.18, c, x, h / 2, z); box(g, w + 0.06, 0.08, 0.26, "#e6dfd0", x, h + 0.02, z);
  for (let i = 0; i < w * 5; i++) box(g, 0.14, 0.06, 0.01, "#b8644f", x - w / 2 + 0.2 + ((i * 0.83) % (w - 0.4)), 0.15 + ((i * 0.37) % (h - 0.3)), z + 0.1);
};
const varal = (g: G, x: number, y: number, z: number) => {
  box(g, 2.4, 0.012, 0.012, "#f3ead2", x, y, z);
  ["#e2453c", "#5a8fc2", "#ffd34d", "#f3ead2", "#7b5ac9"].forEach((c, i) => {
    const o = grupo(g, x - 0.9 + i * 0.45, y, z);
    box(o, 0.3, 0.42 + (i % 2) * 0.14, 0.02, c, 0, -0.23 - (i % 2) * 0.07, 0); for (const s of [-1, 1]) box(o, 0.035, 0.08, 0.04, "#a8724a", s * 0.11, 0, 0);
    anima(o, (t) => { o.rotation.x = 0.22 * Math.sin(t * 2.1 + i * 0.9); });
  });
};
const banco = (g: G, x: number, z: number) => {
  for (let i = 0; i < 3; i++) box(g, 1.7, 0.07, 0.15, "#a8724a", x, 0.52, z - 0.18 + i * 0.17);
  for (let i = 0; i < 3; i++) box(g, 1.7, 0.12, 0.05, "#a8724a", x, 0.72 + i * 0.17, z - 0.28);
  for (const s of [-1, 1]) { box(g, 0.08, 0.55, 0.45, "#2f5f4a", x + s * 0.75, 0.27, z); box(g, 0.07, 0.6, 0.06, "#2f5f4a", x + s * 0.75, 0.8, z - 0.3); }
};
const onibus = (g: G, z: number) => {
  const o = grupo(g, 0, 0, z);
  box(o, 3.6, 1.5, 1.0, "#2f8f6a", 0, 1.1, 0); box(o, 3.62, 0.28, 1.02, "#f3ead2", 0, 0.75, 0); box(o, 3.4, 0.12, 0.9, "#f3ead2", 0, 1.92, 0);
  for (let i = 0; i < 5; i++) box(o, 0.5, 0.55, 0.04, "#9fd4ef", -1.35 + i * 0.66, 1.4, 0.51);
  for (const x of [-1.2, 1.2]) { const r = cyl(o, 0.3, 0.3, 1.1, "#221f2e", x, 0.3, 0); r.rotation.x = Math.PI / 2; }
  anima(o, (t) => { o.position.x = -9 + ((t * 2.6 + 4) % 20); o.position.y = 0.015 * Math.sin(t * 14); });
};
const carro = (g: G, z: number, cor: string, vel: number, fase: number) => {
  const o = grupo(g, 0, 0, z);
  box(o, 1.5, 0.42, 0.7, cor, 0, 0.45, 0); box(o, 0.85, 0.36, 0.66, cor, -0.1, 0.82, 0); box(o, 0.65, 0.24, 0.68, "#9fd4ef", -0.1, 0.83, 0.01);
  for (const x of [-0.5, 0.5]) { const r = cyl(o, 0.18, 0.18, 0.76, "#221f2e", x, 0.2, 0); r.rotation.x = Math.PI / 2; }
  ball(o, 0.07, "#fff3b0", vel > 0 ? 0.76 : -0.76, 0.5, 0.2);
  anima(o, (t) => { o.position.x = Math.sign(vel) * (-7 + ((t * Math.abs(vel) + fase) % 14)); });
};
const igrejinha = (g: G, x: number, z: number, l: Luz) => {
  casa(g, x, z, 2.6, 2.7, "#f3ead2", "#b8644f", l);
  box(g, 0.8, 4.4, 0.8, "#f3ead2", x + 1.7, 2.2, z); add(g, new THREE.ConeGeometry(0.65, 0.9, 4), "#b8644f", x + 1.7, 4.85, z).rotation.y = Math.PI / 4;
  box(g, 0.08, 0.6, 0.08, "#6b4630", x + 1.7, 5.55, z); box(g, 0.34, 0.08, 0.08, "#6b4630", x + 1.7, 5.62, z);
};
const bairro = (g: G, z: number, l: Luz) => {
  const cores = [["#ecdab2", "#d27a62"], ["#8fc0b0", "#8f97a8"], ["#f0a68a", "#b8644f"], ["#c9b3e0", "#8e7aa0"], ["#f2d27a", "#a9584a"]];
  cores.forEach(([p, t], i) => casa(g, -7.2 + i * 3.5, z - (i % 2) * 0.8, 3.0, 2.6 + (i % 3) * 0.55, p, t, l));
  for (let i = 0; i < 4; i++) { const cx = -5.5 + i * 3.5; cyl(g, 0.36, 0.36, 0.45, "#3f78b5", cx, 4.6 + (i % 2) * 0.5, z - 1); cyl(g, 0.4, 0.4, 0.07, "#2f5f8a", cx, 4.86 + (i % 2) * 0.5, z - 1); }
};
const morros = (g: G) => {
  for (const [x, s] of [[-14, 9], [3, 12], [18, 8]]) { const o = ball(g, 1, "#78b257", x, 0, -28); o.scale.set(s, s * 0.45, 4); }
  for (let i = 0; i < 46; i++) box(g, 0.7, 0.6, 0.3, ["#e2a27a", "#f3ead2", "#c4694a", "#8fb0c9", "#f2d27a"][i % 5], -9 + ((i * 1.9) % 18), 0.7 + ((i * 0.77) % 2.6), -22.5);
};
const flores = (g: G, n: number) => { for (let i = 0; i < n; i++) { const x = ((i * 1.7) % 7) - 3.5, z = -1 - ((i * 0.9) % 3); cyl(g, 0.012, 0.012, 0.12, "#4d7a3a", x, 0.06, z); ball(g, 0.055, ["#e2453c", "#ffd34d", "#9b6fd0", "#ffffff"][i % 4], x, 0.13, z); } };

/** folhas ao vento e chuva, na frente e atrás dos personagens */
export const tempo = (clima: Clima, fora: boolean): THREE.Group => {
  const g = new THREE.Group();
  if (!fora) return g;
  if (clima === "chuva") {
    const geo = new THREE.BoxGeometry(0.008, 0.22, 0.008), m = new THREE.MeshBasicMaterial({ color: "#dcecff", transparent: true, opacity: 0.55, depthWrite: false });
    for (let i = 0; i < 420; i++) {
      const d = new THREE.Mesh(geo, m); d.layers.set(NOINK); d.rotation.z = 0.12; g.add(d);
      const x = ((i * 2.618) % 9) - 4.5, z = -5 + ((i * 1.373) % 7), f = (i * 0.618) % 1;
      anima(d, (t) => d.position.set(x, 5 * (1 - ((t * 1.5 + f) % 1)), z));
    }
  }
  const n = clima === "vento" ? 34 : clima === "limpo" ? 6 : 0;
  for (let i = 0; i < n; i++) {
    const f = leve(g, new THREE.CircleGeometry(0.045, 5), ["#d99a3d", "#7fae48", "#c4694a"][i % 3], 0, 0, 0);
    const v = clima === "vento" ? 1.5 : 0.35, p = (i * 0.618) % 1;
    anima(f, (t) => {
      const k = (t * v * (0.12 + 0.05 * (i % 3)) + p) % 1;
      f.position.set(-3.5 + 7 * ((k + p * 3) % 1), 3.6 * (1 - k) + 0.15 * Math.sin(t * 3 + i), -3 + ((i * 1.37) % 3.4));
      f.rotation.set(t * 3 + i, t * 2, t * 4 + i);
    });
  }
  return g;
};
export const FORA: Local[] = ["porta", "rua", "parque", "quintal", "praca", "ponto"];

export const mundo = (local: Local, l: Luz, clima: Clima = "limpo"): THREE.Group => {
  const g = new THREE.Group();
  const chao = (m: THREE.Material) => { const o = add(g, new THREE.PlaneGeometry(60, 60), m, 0, 0, 0); o.rotation.x = -Math.PI / 2; o.castShadow = false; };
  const parede = (c: string, rodape = "#8a5a3c") => {
    add(g, new THREE.PlaneGeometry(24, 9), pintado(c, "rgba(90,50,40,.12)", 64, 0, 14, 1), 0, 4.5, -2.6).castShadow = false;
    box(g, 14, 0.14, 0.04, rodape, 0, 0.07, -2.58); box(g, 14, 0.09, 0.06, "#f3ead2", 0, 3.55, -2.57);
  };
  const vidro = (x: number, y: number, w: number, h: number) => { // chuva na janela
    janela(g, x, y, -2.6, clima === "chuva" ? "noite" : l, w, h);
    if (clima === "chuva") for (let i = 0; i < 26; i++) {
      const d = leve(g, new THREE.PlaneGeometry(0.008, 0.11), "#dcecff", 0, 0, -2.5, 0.7);
      anima(d, (t) => d.position.set(x - w / 2 + ((i * 0.618) % 1) * w, y + h / 2 - ((t * 1.3 + i * 0.37) % 1) * h, -2.5));
    }
  };
  if (local === "cozinha") {
    chao(pintado("#c96f52", "rgba(250,235,220,.55)", 64, 64, 34, 34)); parede("#f2d9a0");
    azulejo(g, 6, 1.0, 0, 1.55, -2.585);
    vidro(-0.55, 2.55, 1.05, 0.95); cortina(g, -0.55, 2.55, -2.6, 1.05, 0.95, "#e2685a", 0);
    box(g, 2.5, 0.95, 0.6, "#5f9aa0", -0.75, 0.48, -2.25); box(g, 2.6, 0.09, 0.66, "#e6dfd0", -0.75, 1.0, -2.25);
    for (let i = 0; i < 4; i++) { box(g, 0.54, 0.72, 0.03, "#70adb3", -1.66 + i * 0.6, 0.48, -1.94); ball(g, 0.03, "#e8c45a", -1.48 + i * 0.6, 0.68, -1.9); }
    cyl(g, 0.17, 0.19, 0.34, "#c4694a", -1.55, 1.22, -2.2); cyl(g, 0.19, 0.16, 0.24, "#d27a52", -1.55, 1.5, -2.2); ball(g, 0.05, "#c4694a", -1.55, 1.66, -2.2); // filtro de barro
    cyl(g, 0.1, 0.12, 0.2, "#c0353a", -0.85, 1.15, -2.2); box(g, 0.16, 0.03, 0.03, "#c0353a", -0.72, 1.18, -2.2).rotation.z = 0.5; // chaleira
    for (let i = 0; i < 3; i++) { cyl(g, 0.11, 0.11, 0.2 + i * 0.06, "#d9dde0", -0.4 + i * 0.27, 1.15 + i * 0.03, -2.3); cyl(g, 0.12, 0.12, 0.05, "#c0353a", -0.4 + i * 0.27, 1.28 + i * 0.06, -2.3); }
    box(g, 0.85, 1.9, 0.65, "#e8ecef", 1.3, 0.95, -2.25); box(g, 0.87, 0.03, 0.67, "#b9c0c8", 1.3, 1.3, -2.25); box(g, 0.05, 0.4, 0.06, "#8a8f98", 0.98, 1.6, -1.9); box(g, 0.05, 0.5, 0.06, "#8a8f98", 0.98, 0.95, -1.9);
    ["#ffd34d", "#e2453c", "#5a8fc2"].forEach((c, i) => box(g, 0.12, 0.1, 0.02, c, 1.2 + i * 0.16, 1.65 - (i % 2) * 0.12, -1.91)); // ímãs
    pintura(g, 0.6, 0.45, 1.3, 2.18, -1.93, 128, 96, (c) => { c.fillStyle = "#fff"; c.fillRect(0, 0, 128, 96); c.strokeStyle = "#c0353a"; c.lineWidth = 3; for (let x = 8; x < 128; x += 16) { c.beginPath(); c.moveTo(x, 0); c.lineTo(x, 96); c.stroke(); } });
    for (let i = 0; i < 3; i++) { box(g, 0.02, 0.2, 0.02, "#6b4630", 0.35 + i * 0.22, 2.55, -2.52); const p = cyl(g, 0.1, 0.1, 0.05, i % 2 ? "#3a3d47" : "#c4694a", 0.35 + i * 0.22, 2.34, -2.52); p.rotation.x = Math.PI / 2; }
    relogio(g, 0.45, 3.0, -2.55); gato(g, 0.35, 1.04, -2.1, "#3a3440");
  } else if (local === "sala") {
    chao(pintado("#a8724a", "rgba(50,25,15,.45)", 64, 0, 24, 8)); parede("#a9c2a0");
    vidro(0.9, 2.3, 1.1, 1.3); cortina(g, 0.9, 2.3, -2.6, 1.1, 1.3, "#e8b45a", 1);
    for (const [x, y, c] of [[-1.25, 2.45, "#ffd9b0"], [-0.62, 2.75, "#9fc4e8"], [-0.6, 2.05, "#f3c0c8"]] as const) { quadro(g, x, y, -2.55, c); ball(g, 0.09, "#f0c8a0", x, y + 0.05, -2.48); box(g, 0.2, 0.16, 0.02, "#6b5a80", x, y - 0.15, -2.48); }
    relogio(g, 0.05, 3.1, -2.55);
    box(g, 2.3, 0.45, 0.85, "#c25a5a", -0.55, 0.4, -2.05); box(g, 2.3, 0.75, 0.25, "#b34c50", -0.55, 0.85, -2.4);
    for (const s of [-1, 1]) box(g, 0.28, 0.72, 0.9, "#b34c50", -0.55 + s * 1.2, 0.5, -2.05);
    box(g, 0.85, 0.52, 0.04, "#f3ead2", -0.9, 1.05, -2.25); for (let i = 0; i < 9; i++) ball(g, 0.035, "#e8c45a", -1.25 + i * 0.088, 0.79, -2.22); // manta de crochê
    for (const [x, c] of [[-1.35, "#ffd34d"], [0.2, "#5a8fc2"]] as const) box(g, 0.4, 0.36, 0.14, c, x, 0.84, -2.15).rotation.z = x < 0 ? 0.2 : -0.2;
    box(g, 0.75, 0.55, 0.5, "#7a4f33", 1.3, 0.28, -2.2); box(g, 0.7, 0.45, 0.14, "#2f2a36", 1.3, 0.8, -2.25); const tv = box(g, 0.56, 0.33, 0.02, "#7fb8e8", 1.3, 0.81, -2.17);
    anima(tv, (t) => { tv.scale.y = 1 - 0.04 * (Math.floor(t * 6) % 2); });
    planta(g, -1.95, -1.9);
    const tp = add(g, new THREE.CircleGeometry(1.5, 40), "#c4694a", 0, 0.011, -0.5); tp.rotation.x = -Math.PI / 2; tp.scale.y = 0.6;
    const tp2 = add(g, new THREE.CircleGeometry(1.05, 40), "#e8b45a", 0, 0.016, -0.5); tp2.rotation.x = -Math.PI / 2; tp2.scale.y = 0.6;
    gato(g, 0.2, 0.63, -1.9);
  } else if (local === "quarto") {
    chao(pintado("#b98a63", "rgba(50,25,15,.45)", 64, 0, 24, 8)); parede("#a9a8d4");
    vidro(-0.85, 2.25, 1.15, 1.25); cortina(g, -0.85, 2.25, -2.6, 1.15, 1.25, "#7b5ac9", 2);
    box(g, 1.7, 0.5, 2.0, "#f3ead2", 0.95, 0.35, -1.7); box(g, 1.72, 0.16, 1.3, "#4f7fb8", 0.95, 0.66, -1.35); box(g, 1.2, 0.18, 0.4, "#ffffff", 0.95, 0.72, -2.35);
    for (let i = 0; i < 4; i++) for (let j = 0; j < 3; j++) box(g, 0.36, 0.01, 0.36, ["#ffd34d", "#e2685a", "#8fc0b0"][(i + j) % 3], 0.35 + i * 0.4, 0.75, -1.85 + j * 0.4); // colcha de retalhos
    box(g, 1.85, 1.25, 0.14, "#7a4f33", 0.95, 0.65, -2.52); box(g, 0.55, 0.65, 0.45, "#8a5a3c", -0.5, 0.33, -2.3); ball(g, 0.035, "#e8c45a", -0.5, 0.45, -2.06);
    cyl(g, 0.03, 0.05, 0.3, "#6b4630", -0.5, 0.8, -2.3); cyl(g, 0.12, 0.22, 0.24, "#ffd98a", -0.5, 1.05, -2.3);
    box(g, 0.95, 2.6, 0.55, "#8a5a3c", -2.0, 1.3, -2.3); for (const s of [-1, 1]) ball(g, 0.04, "#e8c45a", -2.0 + s * 0.08, 1.3, -2.0); box(g, 0.02, 2.5, 0.02, "#6b4630", -2.0, 1.3, -2.02);
    quadro(g, 0.55, 2.35, -2.55, "#c25a7a"); quadro(g, 1.35, 2.65, -2.55, "#ffd9b0");
    for (const s of [-1, 1]) box(g, 0.035, 0.4, 0.02, "#6b4630", 0.95 + s * 0.11, 2.8 - 0.11, -2.55).rotation.z = s * 0.5;
    box(g, 0.05, 0.42, 0.03, "#6b4630", 0.95, 3.2, -2.55); box(g, 0.26, 0.05, 0.03, "#6b4630", 0.95, 3.28, -2.55);
  } else if (local === "hospital") {
    chao(pintado("#cfd8d4", "rgba(80,110,110,.3)", 128, 128, 26, 26)); parede("#d6ece6", "#5f9aa0");
    box(g, 14, 0.2, 0.03, "#5f9aa0", 0, 1.3, -2.58); placa(g, "HOSPITAL SÃO LUCAS", -0.1, 3.1, -2.55, 2.0, 0.3, "#3f8f86", "#ffffff");
    vidro(-1.15, 2.2, 0.9, 1.0);
    box(g, 1.7, 0.2, 0.8, "#f3f6f8", 0.8, 0.7, -2.0); box(g, 1.2, 0.08, 0.82, "#8fc0e0", 0.55, 0.84, -2.0); box(g, 0.42, 0.16, 0.6, "#ffffff", 1.35, 0.9, -2.0);
    for (const x of [0.05, 1.55]) for (const z of [-2.3, -1.7]) cyl(g, 0.035, 0.035, 0.6, "#9aa4ae", x, 0.3, z);
    cyl(g, 0.02, 0.02, 1.9, "#9aa4ae", -0.35, 0.95, -2.3); box(g, 0.18, 0.28, 0.08, "#cfe8fa", -0.35, 1.85, -2.3);
    box(g, 0.6, 0.45, 0.1, "#2f3340", 1.3, 1.85, -2.5);
    for (let i = 0; i < 9; i++) { const p = leve(g, new THREE.BoxGeometry(0.06, 0.02, 0.01), "#6dff9a", 1.05 + i * 0.062, 1.85, -2.43); anima(p, (t) => { p.position.y = 1.85 + (Math.floor(t * 8) % 9 === i ? 0.13 : 0); }); }
    box(g, 0.28, 0.08, 0.02, "#c0353a", -0.55, 2.55, -2.56); box(g, 0.08, 0.28, 0.02, "#c0353a", -0.55, 2.55, -2.55); planta(g, -1.9, -2.0);
  } else if (local === "escola") {
    chao(pintado("#c9a274", "rgba(60,40,20,.4)", 128, 128, 26, 26)); parede("#f2e2b0", "#3f6fb5");
    box(g, 2.7, 1.3, 0.06, "#8a5a3c", -0.2, 2.15, -2.56); pintura(g, 2.5, 1.12, -0.2, 2.15, -2.5, 512, 230, (c) => {
      c.fillStyle = "#2f5f4a"; c.fillRect(0, 0, 512, 230); c.fillStyle = "#e8f2e8"; c.font = "bold 54px sans-serif"; c.fillText("a  e  i  o  u", 90, 80); c.font = "44px sans-serif"; c.fillText("2 + 2 = 4", 150, 165);
    });
    ["#e2453c", "#ffd34d", "#5a8fc2", "#72b853", "#9b6fd0", "#f08a2c"].forEach((c, i) => box(g, 0.3, 0.38, 0.02, c, -1.5 + i * 0.56, 3.15, -2.55).rotation.z = (i % 2 ? 1 : -1) * 0.07);
    for (const x of [-1.35, 1.35]) { box(g, 0.8, 0.07, 0.5, "#a8724a", x, 0.72, -1.7); for (const s of [-1, 1]) cyl(g, 0.03, 0.03, 0.7, "#6b7080", x + s * 0.34, 0.35, -1.7); box(g, 0.3, 0.05, 0.22, "#e2685a", x, 0.79, -1.7); }
    relogio(g, 1.5, 2.6, -2.55); ball(g, 0.2, "#3f8fc2", -1.75, 1.05, -2.3); cyl(g, 0.05, 0.14, 0.2, "#6b4630", -1.75, 0.82, -2.3); box(g, 0.7, 0.75, 0.4, "#8a5a3c", -1.75, 0.37, -2.35);
  } else if (local === "igreja") {
    chao(pintado("#8c5a44", "rgba(40,20,10,.4)", 64, 0, 24, 8)); parede("#f3e6c8", "#6b4630");
    const tapete = add(g, new THREE.PlaneGeometry(1.1, 6), "#a9353f", 0, 0.012, 0); tapete.rotation.x = -Math.PI / 2;
    for (const x of [-1.5, 0, 1.5]) pintura(g, 0.7, 1.7, x, 2.45, -2.55, 128, 310, (c) => {
      const cores = ["#e2453c", "#ffd34d", "#5a8fc2", "#72b853", "#9b6fd0", "#f08a2c"];
      c.beginPath(); c.moveTo(0, 310); c.lineTo(0, 70); c.quadraticCurveTo(64, -40, 128, 70); c.lineTo(128, 310); c.clip();
      for (let i = 0; i < 5; i++) for (let j = 0; j < 9; j++) { c.fillStyle = cores[(i * 2 + j * 3) % 6]; c.fillRect(i * 27, j * 36, 27, 36); c.strokeStyle = "#241726"; c.lineWidth = 4; c.strokeRect(i * 27, j * 36, 27, 36); }
    });
    box(g, 0.1, 0.9, 0.06, "#6b4630", 0, 3.95, -2.5); box(g, 0.55, 0.1, 0.06, "#6b4630", 0, 4.1, -2.5);
    for (const z of [-1.9, -1.0]) for (const s of [-1, 1]) { box(g, 1.1, 0.08, 0.35, "#8a5a3c", s * 1.55, 0.5, z); box(g, 1.1, 0.5, 0.07, "#7a4f33", s * 1.55, 0.78, z - 0.18); box(g, 0.08, 0.5, 0.36, "#6b4630", s * 1.02, 0.25, z); }
    for (const x of [-0.7, 0.7]) { cyl(g, 0.04, 0.07, 1.1, "#e8c45a", x, 0.55, -2.3); cyl(g, 0.035, 0.035, 0.2, "#fff8e8", x, 1.2, -2.3); const f = leve(g, new THREE.SphereGeometry(0.045, 10, 8), "#ffc23a", x, 1.36, -2.3); anima(f, (t) => f.scale.set(1, 1.3 + 0.35 * Math.sin(t * 13 + x), 1)); }
  } else if (local === "porta") {
    chao(pintado("#c9b79c", "rgba(70,50,40,.4)", 128, 128, 30, 30));
    box(g, 4.6, 4.2, 0.3, "#e3a777", 0, 2.1, -2.7); for (let i = 0; i < 16; i++) cyl(g, 0.16, 0.16, 0.9, i % 2 ? "#b8644f" : "#c9735a", -2.4 + i * 0.32, 4.3, -2.45).rotation.x = Math.PI / 2 - 0.35;
    porta(g, 0, -2.52, "#3f6fb5"); for (const s of [-1, 1]) { janela(g, s * 1.45, 1.75, -2.55, l === "dia" ? "tarde" : l, 0.75, 0.95); box(g, 0.85, 0.16, 0.2, "#8a5a3c", s * 1.45, 1.15, -2.42); for (let i = 0; i < 6; i++) ball(g, 0.06, i % 2 ? "#e2453c" : "#4f9a48", s * 1.45 - 0.3 + i * 0.12, 1.29, -2.4); }
    placa(g, "27", 0.92, 2.2, -2.53, 0.34, 0.24, "#2f5f8a", "#ffffff"); ball(g, 0.11, l === "dia" ? "#e9e4d4" : "#ffe29a", -0.92, 2.35, -2.45);
    box(g, 1.6, 0.14, 0.7, "#b7b4ad", 0, 0.07, -2.2); box(g, 0.8, 0.02, 0.4, "#8c5a44", 0, 0.16, -2.1);
    planta(g, -1.1, -2.1); planta(g, 1.15, -2.1); muro(g, -3.3, -2.3, 1.8, 1.5, "#8fc0b0"); muro(g, 3.3, -2.3, 1.8, 1.5, "#f2d27a");
    arvore(g, -4.5, -5, 4); arvore(g, 4.6, -6, 5); gato(g, 0.7, 0.14, -2.0, "#f3ead2"); fios(g, -3.5); nuvens(g, -30, l, clima); lua(g, l, -30); passaros(g, 4.7, -6, l);
  } else if (local === "quintal") {
    chao(pintado("#c96f52", "rgba(250,235,220,.45)", 64, 64, 34, 34));
    muro(g, 0, -2.8, 12, 1.9, "#f0e4c8"); varal(g, -0.4, 2.55, -2.2); for (const x of [-1.65, 0.85]) cyl(g, 0.04, 0.05, 2.7, "#6b7080", x, 1.35, -2.25);
    box(g, 0.75, 0.75, 0.5, "#d9dde0", 1.55, 0.6, -2.4); box(g, 0.6, 0.08, 0.4, "#9aa4ae", 1.55, 1.0, -2.38); cyl(g, 0.02, 0.02, 0.3, "#9aa4ae", 1.55, 1.2, -2.6); // tanque
    cyl(g, 0.22, 0.17, 0.3, "#3f78b5", 1.0, 0.15, -2.0); box(g, 0.04, 1.3, 0.04, "#a8724a", 2.0, 0.65, -2.2).rotation.z = -0.15;
    for (const x of [-2.0, -1.5, -0.3, 0.3]) planta(g, x, -2.45);
    arvore(g, -3.2, -4.2, 4.4); for (let i = 0; i < 12; i++) ball(g, 0.1, "#f08a2c", -3.2 + ((i * 0.53) % 1.6) - 0.8, 2.5 + ((i * 0.37) % 1.2), -3.6);
    bairro(g, -9, l); cachorro(g, -1.15, -1.5); nuvens(g, -30, l, clima); lua(g, l, -30); passaros(g, 4.4, -6, l); morros(g);
  } else if (local === "rua") {
    chao(pintado("#8c8892", "rgba(40,30,40,.18)", 0, 0, 40, 40));
    box(g, 40, 0.14, 1.0, "#cfc8ba", 0, 0.07, -2.3); for (let i = -12; i < 12; i++) box(g, 0.04, 0.01, 1.0, "#a39c90", i * 0.8, 0.146, -2.3);
    for (let i = -8; i < 8; i++) box(g, 0.8, 0.012, 0.12, "#ffd34d", i * 1.6, 0.008, -4.3);
    bairro(g, -7.5, l); carro(g, -3.6, "#e2453c", 1.9, 2); carro(g, -5.1, "#3f6fb5", -1.4, 8);
    poste(g, -1.85, -2.4, l); poste(g, 2.3, -2.4, l); fios(g, -2.45); cachorro(g, 1.25, -2.25, "#d9a45a");
    for (const [x, h] of [[-3.6, 3.2], [4.2, 3.4]]) arvore(g, x, -6, h);
    nuvens(g, -30, l, clima); lua(g, l, -30); passaros(g, 5, -9, l); morros(g);
  } else if (local === "ponto") {
    chao(pintado("#8c8892", "rgba(40,30,40,.18)", 0, 0, 40, 40));
    box(g, 40, 0.14, 1.5, "#cfc8ba", 0, 0.07, -1.9);
    for (const x of [-1.5, 1.5]) cyl(g, 0.05, 0.05, 2.7, "#3a3d47", x, 1.35, -2.35);
    box(g, 3.4, 0.12, 0.9, "#c0353a", 0, 2.75, -2.15); placa(g, "PONTO DE ÔNIBUS", 0, 2.53, -1.75, 2.1, 0.26, "#f3ead2", "#2f3340");
    banco(g, -0.2, -2.25); placa(g, "TERMINAL LIMÃO", 0.9, 1.65, -2.33, 0.8, 0.22, "#2f5f8a", "#ffffff");
    onibus(g, -4.2); bairro(g, -8, l); poste(g, -2.6, -2.5, l); fios(g, -2.6); nuvens(g, -30, l, clima); lua(g, l, -30); passaros(g, 5, -9, l); morros(g);
  } else if (local === "praca") {
    chao(pintado("#74b455", "rgba(40,90,30,.12)", 0, 0, 40, 40));
    const cam = add(g, new THREE.PlaneGeometry(2.4, 14), pintado("#d9cdb4", "rgba(90,70,50,.4)", 64, 64, 3, 16), 0, 0.012, -2); cam.rotation.x = -Math.PI / 2;
    cyl(g, 1.15, 1.25, 0.34, "#cfc8ba", -1.5, 0.17, -4); cyl(g, 1.0, 1.0, 0.06, "#6cc0f0", -1.5, 0.36, -4); cyl(g, 0.12, 0.2, 1.1, "#cfc8ba", -1.5, 0.85, -4); cyl(g, 0.45, 0.2, 0.14, "#cfc8ba", -1.5, 1.42, -4);
    for (let i = 0; i < 30; i++) { const d = leve(g, new THREE.SphereGeometry(0.028, 6, 6), "#d6f0ff", 0, 0, 0), a = i * 2.4; anima(d, (t) => { const k = (t * 0.9 + i * 0.137) % 1; d.position.set(-1.5 + Math.cos(a) * 0.75 * k, 1.5 + 1.6 * k - 2.7 * k * k, -4 + Math.sin(a) * 0.75 * k); }); }
    banco(g, 1.3, -2.3); igrejinha(g, 0.7, -11, l); bairro(g, -16, l);
    for (const [x, z, h] of [[-3.3, -5, 4.2], [3.3, -6, 4.8], [-5.5, -10, 5], [5.5, -10, 5]]) arvore(g, x, z, h);
    poste(g, -2.3, -2.6, l); flores(g, 34); box(g, 0.6, 0.5, 0.4, "#f3ead2", 2.55, 0.75, -3); add(g, new THREE.ConeGeometry(0.6, 0.35, 12), "#e2453c", 2.55, 1.75, -3); cyl(g, 0.025, 0.025, 0.7, "#6b7080", 2.55, 1.25, -3);
    nuvens(g, -30, l, clima); lua(g, l, -30); passaros(g, 4.8, -8, l); morros(g);
  } else {
    chao(pintado("#74b455", "rgba(40,90,30,.12)", 0, 0, 40, 40));
    for (const [x, z, h] of [[-3.2, -5, 4.2], [2.9, -6, 5], [-0.6, -11, 4.5], [6, -10, 5], [-7, -9, 5], [1.4, -14, 5], [-4, -15, 6]]) arvore(g, x, z, h);
    banco(g, -0.2, -2.1); flores(g, 48); cachorro(g, 1.35, -1.7); muro(g, 0, -17, 30, 1.2, "#f0e4c8");
    nuvens(g, -30, l, clima); lua(g, l, -30); passaros(g, 4.6, -7, l); morros(g);
  }
  return g;
};

/** objetos de cena, numa mesinha na frente */
export const objetos = (lista: string[]): THREE.Group => {
  const g = new THREE.Group();
  if (!lista.length) return g;
  const mesa = lista.some((o) => o !== "mala" && o !== "bicicleta");
  if (mesa) {
    cyl(g, 0.46, 0.46, 0.06, "#a8724a", 0, 0.72, 0); cyl(g, 0.06, 0.1, 0.7, "#7a4f33", 0, 0.35, 0);
  }
  lista.forEach((o, i) => {
    const x = (i - (lista.length - 1) / 2) * 0.28, y = 0.75;
    if (o === "xicara") { cyl(g, 0.07, 0.055, 0.12, "#ffffff", x, y + 0.06, 0.1); }
    else if (o === "carta") { box(g, 0.3, 0.02, 0.2, "#fff8e8", x, y + 0.01, 0.12).rotation.y = 0.35; ball(g, 0.025, "#c0353a", x, y + 0.03, 0.12); }
    else if (o === "bolo") { cyl(g, 0.17, 0.17, 0.12, "#e8a0a8", x, y + 0.06, 0); cyl(g, 0.175, 0.175, 0.03, "#fff3d8", x, y + 0.135, 0); }
    else if (o === "flores") { cyl(g, 0.06, 0.08, 0.2, "#5a8fc2", x, y + 0.1, 0); for (const [dx, dy, c] of [[0, 0.33, "#e2453c"], [-0.09, 0.28, "#ffd34d"], [0.09, 0.27, "#9b6fd0"]] as const) ball(g, 0.055, c, x + dx, y + dy, 0); }
    else if (o === "telefone") { box(g, 0.14, 0.025, 0.26, "#221f2e", x, y + 0.013, 0.12); box(g, 0.11, 0.01, 0.2, "#7fd0ff", x, y + 0.03, 0.12); }
    else if (o === "foto") { box(g, 0.22, 0.28, 0.04, "#6b4630", x, y + 0.14, 0); box(g, 0.16, 0.21, 0.02, "#ffd9b0", x, y + 0.14, 0.03); }
    else if (o === "caixa") { box(g, 0.3, 0.18, 0.24, "#c99067", x, y + 0.09, 0); box(g, 0.32, 0.05, 0.26, "#a8724a", x, y + 0.2, 0); }
    else if (o === "bicicleta") {
      const bx = mesa ? -0.8 : 0;
      for (const s of [-1, 1]) { add(g, new THREE.TorusGeometry(0.24, 0.035, 8, 24), "#2f3340", bx + s * 0.32, 0.27, 0.1); }
      for (const [dx, dy, len, ang] of [[-0.16, 0.38, 0.4, 0.95], [0.04, 0.38, 0.38, -0.9], [-0.02, 0.5, 0.44, Math.PI / 2], [0.27, 0.48, 0.46, 0.25]] as const)
        box(g, 0.045, len, 0.045, "#c0353a", bx + dx, dy, 0.1).rotation.z = ang;
      box(g, 0.045, 0.16, 0.045, "#c0353a", bx - 0.2, 0.53, 0.1); box(g, 0.18, 0.05, 0.08, "#221f2e", bx - 0.2, 0.6, 0.1); box(g, 0.16, 0.04, 0.06, "#221f2e", bx + 0.2, 0.72, 0.1);
    }
    else if (o === "mala") { const mx = mesa ? 0.75 : 0; box(g, 0.62, 0.46, 0.2, "#8c3b4a", mx, 0.25, 0.1); box(g, 0.24, 0.1, 0.05, "#3b2a20", mx, 0.53, 0.1); }
  });
  return g;
};
