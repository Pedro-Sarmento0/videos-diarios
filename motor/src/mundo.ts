// Cenários 3D pintados (primitivas + textura de canvas). Cada local devolve um grupo; a câmera olha para -z.
import * as THREE from "three";

export type Local = "cozinha" | "sala" | "quarto" | "porta" | "rua" | "parque";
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

export const mundo = (local: Local, l: Luz): THREE.Group => {
  const g = new THREE.Group();
  const chao = (m: THREE.Material) => { const o = add(g, new THREE.PlaneGeometry(60, 60), m, 0, 0, 0); o.rotation.x = -Math.PI / 2; o.castShadow = false; };
  const parede = (c: string) => add(g, new THREE.PlaneGeometry(24, 9), pintado(c, "rgba(90,50,40,.14)", 64, 0, 14, 1), 0, 4.5, -2.6).castShadow = false;
  if (local === "cozinha") {
    chao(pintado("#d8b284", "rgba(70,40,30,.45)", 128, 128, 30, 30)); parede("#e9c58c");
    janela(g, -0.75, 2.25, -2.6, l);
    box(g, 2.6, 0.95, 0.6, "#5f9aa0", -1.4, 0.48, -2.25); box(g, 2.7, 0.09, 0.66, "#f3ead2", -1.4, 1.0, -2.25);
    box(g, 0.85, 1.9, 0.65, "#e8ecef", 1.45, 0.95, -2.25); box(g, 0.05, 0.5, 0.06, "#8a8f98", 1.12, 1.2, -1.9);
    cyl(g, 0.16, 0.13, 0.22, "#c0353a", -1.9, 1.15, -2.2); cyl(g, 0.1, 0.1, 0.3, "#d9a441", -1.45, 1.2, -2.25);
    box(g, 1.1, 0.06, 0.28, "#8a5a3c", 0.75, 2.5, -2.45); for (const [i, c] of ["#c25a7a", "#f08a2c", "#5a8fc2"].entries()) cyl(g, 0.1, 0.1, 0.24, c, 0.4 + i * 0.34, 2.65, -2.45);
  } else if (local === "sala") {
    chao(pintado("#a8724a", "rgba(50,25,15,.45)", 64, 0, 24, 8)); parede("#a9c2a0");
    janela(g, 0.95, 2.25, -2.6, l); quadro(g, -0.85, 2.3, -2.55, "#d9a441"); quadro(g, -0.05, 2.45, -2.55, "#5a8fc2");
    box(g, 2.3, 0.45, 0.85, "#c25a5a", -0.55, 0.4, -2.05); box(g, 2.3, 0.75, 0.25, "#b34c50", -0.55, 0.85, -2.4);
    for (const s of [-1, 1]) box(g, 0.28, 0.72, 0.9, "#b34c50", -0.55 + s * 1.2, 0.5, -2.05);
    planta(g, 1.55, -1.9);
  } else if (local === "quarto") {
    chao(pintado("#b98a63", "rgba(50,25,15,.45)", 64, 0, 24, 8)); parede("#a9a8d4");
    janela(g, -0.95, 2.2, -2.6, l);
    box(g, 1.7, 0.5, 2.0, "#f3ead2", 0.95, 0.35, -1.7); box(g, 1.72, 0.16, 1.3, "#4f7fb8", 0.95, 0.66, -1.35); box(g, 1.2, 0.18, 0.4, "#ffffff", 0.95, 0.72, -2.35);
    box(g, 1.85, 1.25, 0.14, "#7a4f33", 0.95, 0.65, -2.52); box(g, 0.55, 0.65, 0.45, "#8a5a3c", -0.5, 0.33, -2.3);
    cyl(g, 0.03, 0.05, 0.3, "#6b4630", -0.5, 0.8, -2.3); cyl(g, 0.12, 0.22, 0.24, "#ffd98a", -0.5, 1.05, -2.3);
    quadro(g, 0.95, 2.25, -2.55, "#c25a7a");
  } else if (local === "porta") {
    chao(pintado("#c9b79c", "rgba(70,50,40,.4)", 128, 128, 30, 30));
    box(g, 4.6, 4.2, 0.3, "#e3a777", 0, 2.1, -2.7); box(g, 5.0, 0.3, 0.9, "#b8644f", 0, 4.3, -2.5);
    porta(g, 0, -2.52, "#3f6fb5"); janela(g, -1.5, 1.75, -2.55, l === "dia" ? "tarde" : l, 0.75, 0.95); janela(g, 1.5, 1.75, -2.55, l === "dia" ? "tarde" : l, 0.75, 0.95);
    box(g, 1.6, 0.14, 0.7, "#b7b4ad", 0, 0.07, -2.2); planta(g, -1.1, -2.1); planta(g, 1.15, -2.1);
    arvore(g, -4.5, -5, 4); arvore(g, 4.6, -6, 5);
  } else {
    const rua = local === "rua";
    chao(pintado(rua ? "#a9a49c" : "#74b455", rua ? "rgba(60,50,50,.3)" : "rgba(40,90,30,.12)", rua ? 64 : 0, rua ? 64 : 0, 40, 40));
    if (rua) {
      const cores = [["#ecdab2", "#d27a62"], ["#c47a5c", "#8f97a8"], ["#d8a95f", "#b8644f"], ["#e2c49a", "#8e7aa0"]];
      cores.forEach(([p, t], i) => casa(g, -6 + i * 3.6, -7 - (i % 2), 3.1, 2.8 + (i % 3) * 0.5, p, t, l));
      for (const s of [-1, 1]) { cyl(g, 0.05, 0.07, 2.8, "#2f3340", s * 2.1, 1.4, -2.4); ball(g, 0.17, "#ffe29a", s * 2.1, 2.9, -2.4); }
      box(g, 40, 0.12, 0.35, "#e6dfd0", 0, 0.06, -3.2);
    } else {
      for (const [x, z, h] of [[-3.2, -5, 4.2], [2.9, -6, 5], [-0.6, -11, 4.5], [6, -10, 5], [-7, -9, 5]]) arvore(g, x, z, h);
      box(g, 1.7, 0.1, 0.5, "#a8724a", -0.2, 0.55, -2.1); box(g, 1.7, 0.5, 0.08, "#a8724a", -0.2, 0.95, -2.35);
      for (const s of [-1, 1]) box(g, 0.08, 0.55, 0.45, "#2f3340", -0.2 + s * 0.75, 0.27, -2.1);
      for (let i = 0; i < 26; i++) ball(g, 0.06, ["#e2453c", "#ffd34d", "#9b6fd0"][i % 3], ((i * 1.7) % 7) - 3.5, 0.08, -1 - ((i * 0.9) % 3));
    }
    for (const [x, s] of [[-14, 9], [3, 12], [18, 8]]) { const o = ball(g, 1, "#78b257", x, 0, -28); o.scale.set(s, s * 0.45, 4); }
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
