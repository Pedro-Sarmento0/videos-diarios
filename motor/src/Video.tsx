// Short vertical no visual "personagens 2D em mundo 3D": contorno de tinta, desfoque de lente e câmera que desliza.
import React, { useMemo } from "react";
import * as THREE from "three";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { useThree } from "@react-three/fiber";
import { EffectComposer } from "@react-three/postprocessing";
import { ToneMappingEffect, ToneMappingMode } from "postprocessing";
import { InkPass, NOINK } from "./ink";
import { LensBlur } from "./lensblur";
import { Pen, bodyFront, marcos, Gesto, Outfit, Expr } from "./toon";
import { mundo, objetos, tempo, FORA, ceu, tex, LUZES, Local, Luz, Clima } from "./mundo";

export const FPS = 24;
export type Ator = { id: string; expr: Expr; depois?: Expr; x: number; ate?: number; chora?: boolean };
export type Cena = { local: Local; luz: Luz; clima?: Clima; camera: "geral" | "medio" | "close" | "alto"; frames: number; personagens: Ator[]; objetos: string[]; gesto?: { tipo: "ombro" | "maos" | "abraco" | "segurar"; quem: number; objeto?: string } };
export type Historia = { elenco: Record<string, Outfit>; cenas: Cena[] };

const SU = 0.00216; // metros por unidade do desenho (600 x 1000, sola em y = 975)
const suave = (u: number) => { const x = Math.max(0, Math.min(1, u)); return x * x * x * (x * (6 * x - 15) + 10); };
const altura = (o: Outfit) => (o.build === "kid" ? 1.05 : 1.45); // centro aproximado da cabeça (m)

type Card = { mesh: THREE.Mesh; g: CanvasRenderingContext2D; t: THREE.CanvasTexture };
const card = (): Card => {
  const cv = document.createElement("canvas"); cv.width = 900; cv.height = 1500;
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  const geo = new THREE.PlaneGeometry(600 * SU, 1000 * SU); geo.translate(0, (975 - 500) * SU, 0);
  const mesh = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map: t, alphaTest: 0.5, side: THREE.DoubleSide, toneMapped: false }));
  mesh.layers.set(NOINK); mesh.frustumCulled = false;
  return { mesh, g: cv.getContext("2d")!, t };
};
const sombra = () => {
  const m = new THREE.Mesh(new THREE.CircleGeometry(0.34, 24), new THREE.MeshBasicMaterial({ color: "#2a1830", transparent: true, opacity: 0.35, depthWrite: false }));
  m.rotation.x = -Math.PI / 2; m.layers.set(NOINK);
  return m;
};

const desenha = (c: Card, o: Outfit, a: Ator, i: number, u: number, seg: number, tint: string, gesto?: Gesto) => {
  const g = c.g;
  g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = "source-over"; g.clearRect(0, 0, 900, 1500); g.setTransform(1.5, 0, 0, 1.5, 0, 0);
  const andando = a.ate !== undefined && a.ate !== a.x && u < 0.6;
  const expr = a.depois && u > 0.55 ? a.depois : a.expr;
  const pisca = (seg + i * 0.7) % 2.3 < 0.14;
  bodyFront(new Pen(g), o, { expr, mode: andando ? "stroll" : "stand", phase: andando ? (seg * 1.1) % 1 : 0, blink: pisca, seed: i * 3 + 1, headTilt: Math.sin(seg * 1.3 + i) * 1.5, gesto });
  if (a.chora) {
    const y0 = o.build === "kid" ? 505 : 318;
    for (const s of [-1, 1]) {
      const k = (seg * 0.8 + (s > 0 ? 0.5 : 0)) % 1, x = 300 + s * 42, y = y0 + k * 75;
      g.beginPath(); g.moveTo(x, y - 17); g.quadraticCurveTo(x + 13, y + 6, x, y + 9); g.quadraticCurveTo(x - 13, y + 6, x, y - 17);
      g.fillStyle = "#8fd3ff"; g.fill(); g.lineWidth = 3; g.strokeStyle = "#241726"; g.stroke();
    }
  }
  // tinge o personagem com a cor da luz da cena
  g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = "source-atop"; g.fillStyle = tint; g.fillRect(0, 0, 900, 1500);
  c.t.needsUpdate = true;
};
const TINTA: Record<Luz, string> = { dia: "rgba(255,240,220,0)", tarde: "rgba(255,130,60,.16)", noite: "rgba(30,45,120,.30)" };

/** gente passando ao fundo: [z, velocidade em m/s, ponto de partida] */
const PASSAGEM: Partial<Record<Local, [number, number, number][]>> = {
  rua: [[-2.2, 0.55, 1], [-2.45, -0.4, 5]], ponto: [[-1.6, 0.45, 0.5]], praca: [[-3.2, 0.4, 2], [-5.5, -0.5, 6]], parque: [[-3.4, -0.45, 3]],
};
const POVO: Outfit[] = [
  { jacket: "#2f8f6a", pants: "#3b3f52", boots: "#4a3426", cabelo: "curto", hair: "#2a1a14", skin: "#c99067", estampa: "listras" },
  { jacket: "#d9567a", pants: "#3b3f52", boots: "#4a3426", cabelo: "rabo", hair: "#3a2418", dress: "#5a8fc2", estampa: "flores" },
  { jacket: "#e8b45a", pants: "#3b5b9a", boots: "#f4f1ea", cabelo: "cacheado", hair: "#241a20", skin: "#8d5a3c", build: "kid" },
];

const Palco: React.FC<{ h: Historia; n: number; f: number }> = ({ h, n, f }) => {
  const c = h.cenas[n];
  const { camera, scene, gl } = useThree();
  const set = useMemo(() => {
    const root = new THREE.Group();
    root.add(mundo(c.local, c.luz, c.clima), tempo(c.clima ?? "limpo", FORA.includes(c.local)));
    const obj = objetos(c.objetos); obj.position.set(c.personagens.length === 1 ? c.personagens[0].x + 0.72 : 0, 0, c.personagens.length ? 0.45 : 0.55); root.add(obj);
    const cards = c.personagens.map(() => { const k = card(), s = sombra(); root.add(k.mesh, s); return { k, s }; });
    const chuva = c.clima === "chuva" && FORA.includes(c.local);
    const povo = (PASSAGEM[c.local] ?? []).map(([z, vel, ini], i) => { const k = card(), s = sombra(); root.add(k.mesh, s); return { k, s, z, vel, ini, o: POVO[(n + i) % POVO.length] }; });
    const L = chuva ? { ...LUZES[c.luz], ceu: ["#4d566e", "#9aa3b6"] as [string, string], solI: LUZES[c.luz].solI * 0.5 } : LUZES[c.luz];
    const sol = new THREE.DirectionalLight(L.sol, L.solI); sol.position.set(...L.pos); sol.castShadow = true;
    sol.shadow.mapSize.set(1024, 1024); Object.assign(sol.shadow.camera, { left: -7, right: 7, top: 7, bottom: -7 }); sol.shadow.normalBias = 0.03;
    root.add(sol, new THREE.HemisphereLight(L.amb, "#8a6a60", L.ambI));
    if (c.luz === "noite") { const q = new THREE.PointLight("#ffb35c", 9, 9); q.position.set(-0.8, 2.3, -0.6); root.add(q); }
    const fundo = chuva ? tex(64, 512, (g) => { const gr = g.createLinearGradient(0, 0, 0, 320); gr.addColorStop(0, L.ceu[0]); gr.addColorStop(1, L.ceu[1]); g.fillStyle = gr; g.fillRect(0, 0, 64, 512); }) : ceu(c.luz);
    return { root, cards, povo, fundo };
  }, [n]);
  const fx = useMemo(() => ({
    ink: new InkPass(scene, camera as THREE.PerspectiveCamera),
    lens: new LensBlur({ maxCoC: 24, nearScale: 1.2 }),
    tone: new ToneMappingEffect({ mode: ToneMappingMode.NEUTRAL }),
  }), [camera, scene]);

  const u = f / c.frames, seg = f / FPS;
  scene.background = set.fundo;
  set.root.traverse((o) => o.userData.anim?.(seg));
  const xs = c.personagens.map((a) => a.x + ((a.ate ?? a.x) - a.x) * suave(u / 0.6));
  c.personagens.forEach((a, i) => {
    const o = h.elenco[a.id], { k, s } = set.cards[i];
    k.mesh.position.set(xs[i], 0, i * 0.02); s.position.set(xs[i], 0.012, i * 0.02);
    // gesto: começa depois que os bonecos chegam e vai subindo o braço
    let g: Gesto | undefined;
    const G = c.gesto;
    if (G) {
      const t = suave((u - 0.3) / 0.3), eu = marcos(o), j = c.personagens.length > 1 ? 1 - i : -1;
      if (G.tipo === "segurar") {
        if (i === G.quem) g = { maos: [[268, eu.peito + 20], [332, eu.peito + 20]], t, objeto: G.objeto };
      } else if (j >= 0 && (i === G.quem || G.tipo !== "ombro")) {
        const ele = marcos(h.elenco[c.personagens[j].id]), dx = (xs[j] - xs[i]) / SU, lado = dx > 0 ? 1 : -1;
        const alvo: [number, number] = G.tipo === "ombro" ? [300 + dx - lado * ele.meia * 0.75, ele.ombro]
          : G.tipo === "maos" ? [300 + dx / 2, (eu.quadril + ele.quadril) / 2]
          : [300 + dx + lado * ele.meia * 0.7, ele.peito + (i ? 30 : -10)];
        g = { maos: lado > 0 ? [null, alvo] : [alvo, null], t };
      }
      // quem toca fica na frente, senão o braço some atrás do outro
      if (i === G.quem) { k.mesh.position.z = 0.06; s.position.z = 0.06; }
    }
    desenha(k, o, a, i, u, seg, TINTA[c.luz], g);
  });

  set.povo.forEach((q, i) => {
    const x = Math.sign(q.vel) * (-3.5 + ((seg * Math.abs(q.vel) + q.ini) % 7));
    q.k.mesh.position.set(x, 0, q.z); q.s.position.set(x, 0.015, q.z);
    desenha(q.k, q.o, { id: "", expr: "smile", x: 0, ate: 1 }, i + 3, 0, seg, TINTA[c.luz]);
  });

  // câmera: enquadra, aproxima devagar o tempo todo e desliza no começo da cena
  const cam = camera as THREE.PerspectiveCamera;
  const meio = xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : 0;
  const larg = xs.length ? Math.max(...xs) - Math.min(...xs) : 0;
  const cab = xs.length ? altura(h.elenco[c.personagens[0].id]) : 1.1;
  const P = {
    geral: { d: 9.2, y: 2.0, ly: 1.35, x: meio * 0.4, lente: 0 },
    medio: { d: Math.max(5.8, (larg + 1.2) / 0.41), y: 1.7, ly: 1.15, x: meio, lente: 9 },
    close: { d: 3.3, y: cab + 0.1, ly: cab - 0.1, x: xs[0] ?? 0, lente: 13 },
    alto: { d: 8.0, y: 4.2, ly: 0.9, x: meio * 0.4, lente: 5 },
  }[c.camera === "close" && xs.length > 1 ? "medio" : c.camera];
  const lado = n % 2 ? -1 : 1;
  const d = P.d * (1.07 - 0.07 * suave(u * 2.2)) * (1 - 0.06 * u);
  cam.fov = 40; cam.updateProjectionMatrix();
  cam.position.set(P.x + lado * 0.45 * (1 - suave(u * 1.6)), P.y, d);
  cam.lookAt(P.x, P.ly, 0);
  set.cards.forEach(({ k }) => { k.mesh.rotation.y = Math.atan2(cam.position.x - k.mesh.position.x, cam.position.z - k.mesh.position.z); });
  fx.lens.focus = Math.hypot(d, P.y - P.ly);
  fx.lens.cInf = P.lente;
  gl.shadowMap.type = THREE.PCFSoftShadowMap;

  return (
    <>
      <primitive object={set.root} dispose={null} />
      <EffectComposer multisampling={0}>
        <primitive object={fx.ink} dispose={null} />
        {P.lente ? <primitive object={fx.lens.pre} dispose={null} /> : <></>}
        {P.lente ? <primitive object={fx.lens.main} dispose={null} /> : <></>}
        <primitive object={fx.tone} dispose={null} />
      </EffectComposer>
    </>
  );
};

export const Video: React.FC<Historia> = (h) => {
  const f = useCurrentFrame();
  let n = 0, ini = 0;
  while (n < h.cenas.length - 1 && f >= ini + h.cenas[n].frames) ini += h.cenas[n++].frames;
  const l = f - ini;
  const escuro = Math.max(0, 1 - f / 8);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <ThreeCanvas width={720} height={1280} shadows gl={{ antialias: false, stencil: false }} camera={{ fov: 40, near: 0.2, far: 200 }}>
        <Palco key={n} h={h} n={n} f={l} />
      </ThreeCanvas>
      {escuro > 0 && <AbsoluteFill style={{ background: "#000", opacity: escuro }} />}
    </AbsoluteFill>
  );
};
