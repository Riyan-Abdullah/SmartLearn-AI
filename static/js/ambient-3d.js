/**
 * SmartLearn AI — Site-Wide 3D Experience Engine (Three.js WebGL)
 *
 * Provides context-aware 3D WebGL visuals across every page without duplicating
 * the hero/student robot character:
 * 1. Global Ambient 3D Space (`#sl-ambient-3d`): floating polyhedra, orbital rings,
 *    and cursor-parallax cosmic dust tailored to each app preset.
 * 2. Page Emblem 3D Objects (`[data-smartlearn-3d-emblem]`): bespoke interactive
 *    3D centerpieces for Teacher, Admin, Handwriting OCR, GenAI, and Study Agent.
 */

import * as THREE from "../vendor/three/three.module.js";

const REDUCED_MOTION = () =>
  window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

const PRESET_CONFIG = {
  home: { shape: "stars", accent: 0x8b5cf6, secondary: 0xc084fc, particles: 90 },
  auth: { shape: "constellation", accent: 0x8b5cf6, secondary: 0xe879f9, particles: 130 },
  student: { shape: "orbital", accent: 0x8b5cf6, secondary: 0xc084fc, particles: 110 },
  teacher: { shape: "analytics", accent: 0x8b5cf6, secondary: 0xc084fc, particles: 115 },
  admin: { shape: "crystal", accent: 0xc084fc, secondary: 0xe879f9, particles: 120 },
  academics: { shape: "analytics", accent: 0x8b5cf6, secondary: 0x34d399, particles: 115 },
  handwriting: { shape: "lattice", accent: 0xe879f9, secondary: 0xc084fc, particles: 125 },
  genai: { shape: "aurora", accent: 0x8b5cf6, secondary: 0xe879f9, particles: 140 },
  study_agent: { shape: "orbital", accent: 0x34d399, secondary: 0x8b5cf6, particles: 130 },
};

function createSoftParticleTexture() {
  const canvas = document.createElement("canvas");
  canvas.width = 32;
  canvas.height = 32;
  const ctx = canvas.getContext("2d");
  if (ctx) {
    const grad = ctx.createRadialGradient(16, 16, 0, 16, 16, 16);
    grad.addColorStop(0, "rgba(248, 250, 252, 1)");
    grad.addColorStop(0.45, "rgba(192, 132, 252, 0.7)");
    grad.addColorStop(1, "rgba(139, 92, 246, 0)");
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 32, 32);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.needsUpdate = true;
  return tex;
}

function initAmbientBackdrop() {
  const mount = document.getElementById("sl-ambient-3d");
  if (!mount) return;

  const presetKey = (mount.getAttribute("data-3d-preset") || "auth").toLowerCase();
  const cfg = PRESET_CONFIG[presetKey] || PRESET_CONFIG.auth;

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({
      antialias: true,
      alpha: true,
      powerPreference: "low-power",
    });
  } catch {
    return;
  }

  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.35));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.setSize(window.innerWidth, window.innerHeight, false);
  const canvas = renderer.domElement;
  canvas.style.width = "100%";
  canvas.style.height = "100%";
  canvas.style.display = "block";
  canvas.setAttribute("aria-hidden", "true");
  mount.appendChild(canvas);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(
    50,
    window.innerWidth / Math.max(window.innerHeight, 1),
    0.1,
    60
  );
  camera.position.set(0, 0, 10);

  // Studio Lights
  scene.add(new THREE.AmbientLight(0xc084fc, 0.55));
  const rim = new THREE.PointLight(cfg.accent, 2.2, 26);
  rim.position.set(4.5, 4, 5);
  scene.add(rim);
  const fill = new THREE.PointLight(cfg.secondary, 1.6, 26);
  fill.position.set(-5, -3, 4);
  scene.add(fill);

  const root = new THREE.Group();
  scene.add(root);

  // 1. Floating 3D Starfield / Neural Nodes
  const pCount = cfg.particles;
  const positions = new Float32Array(pCount * 3);
  const phases = new Float32Array(pCount);
  for (let i = 0; i < pCount; i++) {
    positions[i * 3] = (Math.random() - 0.5) * 18;
    positions[i * 3 + 1] = (Math.random() - 0.5) * 11;
    positions[i * 3 + 2] = (Math.random() - 0.5) * 8 - 2;
    phases[i] = Math.random() * Math.PI * 2;
  }
  const starGeo = new THREE.BufferGeometry();
  starGeo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
  const starMat = new THREE.PointsMaterial({
    size: 0.14,
    map: createSoftParticleTexture(),
    transparent: true,
    opacity: presetKey === "home" ? 0.45 : 0.65,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  const stars = new THREE.Points(starGeo, starMat);
  root.add(stars);

  // 2. Context-Aware Floating Geometric Depth Accents (kept tasteful in corners/depth)
  const floaters = [];
  if (presetKey !== "home") {
    const wireMatA = new THREE.MeshBasicMaterial({
      color: cfg.accent,
      wireframe: true,
      transparent: true,
      opacity: 0.18,
    });
    const wireMatB = new THREE.MeshBasicMaterial({
      color: cfg.secondary,
      wireframe: true,
      transparent: true,
      opacity: 0.14,
    });

    const createGeo = (type) => {
      switch (type) {
        case "crystal":
          return [new THREE.DodecahedronGeometry(1.75, 0), new THREE.IcosahedronGeometry(1.15, 0)];
        case "lattice":
          return [new THREE.BoxGeometry(2.1, 2.1, 2.1, 2, 2, 2), new THREE.OctahedronGeometry(1.2, 0)];
        case "aurora":
          return [new THREE.TorusKnotGeometry(1.35, 0.32, 72, 12), new THREE.TorusGeometry(1.5, 0.08, 12, 48)];
        case "orbital":
          return [new THREE.TorusGeometry(2.0, 0.06, 12, 56), new THREE.OctahedronGeometry(1.1, 1)];
        case "analytics":
          return [new THREE.OctahedronGeometry(1.55, 0), new THREE.ConeGeometry(1.1, 1.9, 6)];
        default:
          return [new THREE.IcosahedronGeometry(1.8, 1), new THREE.TorusGeometry(1.35, 0.07, 10, 40)];
      }
    };

    const [geoPrimary, geoSecondary] = createGeo(cfg.shape);

    const meshRight = new THREE.Mesh(geoPrimary, wireMatA);
    meshRight.position.set(5.4, 2.2, -3.5);
    root.add(meshRight);
    floaters.push({ mesh: meshRight, baseY: 2.2, sx: 0.16, sy: 0.24, amp: 0.28, offset: 0 });

    const meshLeft = new THREE.Mesh(geoSecondary, wireMatB);
    meshLeft.position.set(-5.6, -2.3, -4.2);
    root.add(meshLeft);
    floaters.push({ mesh: meshLeft, baseY: -2.3, sx: -0.18, sy: 0.2, amp: 0.24, offset: 1.8 });

    // Delicate sweeping orbital ring across background depth
    const ringGeo = new THREE.TorusGeometry(4.4, 0.018, 10, 96);
    const ringMat = new THREE.MeshBasicMaterial({
      color: cfg.secondary,
      transparent: true,
      opacity: 0.14,
    });
    const sweepRing = new THREE.Mesh(ringGeo, ringMat);
    sweepRing.position.set(0.4, -0.2, -5.5);
    sweepRing.rotation.set(1.15, 0.25, 0.35);
    root.add(sweepRing);
    floaters.push({ mesh: sweepRing, baseY: -0.2, sx: 0.04, sy: 0.08, amp: 0.12, offset: 0.9 });
  }

  let targetPx = 0;
  let targetPy = 0;
  let smoothPx = 0;
  let smoothPy = 0;

  window.addEventListener(
    "pointermove",
    (e) => {
      targetPx = (e.clientX / Math.max(window.innerWidth, 1)) * 2 - 1;
      targetPy = -((e.clientY / Math.max(window.innerHeight, 1)) * 2 - 1);
    },
    { passive: true }
  );

  const onResize = () => {
    const w = window.innerWidth;
    const h = Math.max(window.innerHeight, 1);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h, false);
  };
  window.addEventListener("resize", onResize, { passive: true });

  const startTime = performance.now();
  let rafId = null;

  const renderFrame = () => {
    const t = (performance.now() - startTime) * 0.001;
    const reduced = REDUCED_MOTION();

    smoothPx += (targetPx - smoothPx) * 0.05;
    smoothPy += (targetPy - smoothPy) * 0.05;

    root.rotation.y = smoothPx * 0.08 + (reduced ? 0 : Math.sin(t * 0.15) * 0.03);
    root.rotation.x = -smoothPy * 0.05;

    if (!reduced) {
      stars.rotation.y = t * 0.025;
      stars.rotation.x = Math.sin(t * 0.08) * 0.04;
      for (const f of floaters) {
        f.mesh.rotation.x += f.sx * 0.006;
        f.mesh.rotation.y += f.sy * 0.008;
        f.mesh.position.y = f.baseY + Math.sin(t * 0.65 + f.offset) * f.amp;
      }
    }

    renderer.render(scene, camera);
  };

  const animate = () => {
    if (document.hidden) {
      rafId = null;
      return;
    }
    renderFrame();
    rafId = window.requestAnimationFrame(animate);
  };

  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && !rafId) {
      animate();
    }
  });

  animate();
}

function initPage3DEmblems() {
  const mounts = document.querySelectorAll("[data-smartlearn-3d-emblem]");
  if (!mounts.length) return;

  mounts.forEach((mount) => {
    const kind = (mount.getAttribute("data-smartlearn-3d-emblem") || "analytics").toLowerCase();

    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({
        antialias: true,
        alpha: true,
        powerPreference: "low-power",
      });
    } catch {
      return;
    }

    const w = Math.max(mount.clientWidth || 96, 72);
    const h = Math.max(mount.clientHeight || 96, 72);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.2;
    renderer.setSize(w, h, false);

    const canvas = renderer.domElement;
    canvas.style.width = "100%";
    canvas.style.height = "100%";
    canvas.style.display = "block";
    canvas.setAttribute("role", "img");
    mount.appendChild(canvas);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(42, w / h, 0.1, 20);
    camera.position.set(0, 0.25, 3.8);
    camera.lookAt(0, 0, 0);

    // Rich studio lighting
    scene.add(new THREE.HemisphereLight(0xf3e8ff, 0x160d29, 1.1));
    const key = new THREE.DirectionalLight(0xffffff, 2.1);
    key.position.set(2.5, 3.5, 3.5);
    scene.add(key);
    const glow = new THREE.PointLight(0x8b5cf6, 2.8, 10);
    glow.position.set(-1.5, -1.2, 2.2);
    scene.add(glow);

    const group = new THREE.Group();
    scene.add(group);

    const violetMat = new THREE.MeshStandardMaterial({
      color: 0x8b5cf6,
      emissive: 0x4c1d95,
      emissiveIntensity: 0.45,
      metalness: 0.45,
      roughness: 0.22,
    });
    const magentaMat = new THREE.MeshStandardMaterial({
      color: 0xe879f9,
      emissive: 0x86198f,
      emissiveIntensity: 0.5,
      metalness: 0.35,
      roughness: 0.25,
    });
    const silverMat = new THREE.MeshStandardMaterial({
      color: 0xe2e8f0,
      metalness: 0.8,
      roughness: 0.2,
    });
    const ringMat = new THREE.MeshStandardMaterial({
      color: 0xc084fc,
      emissive: 0x6d28d9,
      emissiveIntensity: 0.35,
      metalness: 0.65,
      roughness: 0.25,
    });

    const parts = [];

    if (kind === "admin") {
      // Sovereign Crystal Shield Polyhedron + counter-rotating rings
      const crystal = new THREE.Mesh(new THREE.DodecahedronGeometry(0.76, 0), violetMat);
      group.add(crystal);
      const wire = new THREE.Mesh(
        new THREE.IcosahedronGeometry(0.96, 0),
        new THREE.MeshBasicMaterial({ color: 0xe879f9, wireframe: true, transparent: true, opacity: 0.55 })
      );
      group.add(wire);
      const r1 = new THREE.Mesh(new THREE.TorusGeometry(1.18, 0.045, 12, 48), ringMat);
      r1.rotation.x = Math.PI * 0.38;
      group.add(r1);
      parts.push(
        { mesh: crystal, rx: 0.35, ry: 0.6 },
        { mesh: wire, rx: -0.25, ry: -0.4 },
        { mesh: r1, rx: 0.2, ry: 0.5 }
      );
    } else if (kind === "handwriting") {
      // Deep Learning Neural Tensor Cube + Magenta Synaptic Nodes
      const inner = new THREE.Mesh(new THREE.OctahedronGeometry(0.56, 0), magentaMat);
      group.add(inner);
      const cube = new THREE.Mesh(
        new THREE.BoxGeometry(1.18, 1.18, 1.18),
        new THREE.MeshBasicMaterial({ color: 0xc084fc, wireframe: true, transparent: true, opacity: 0.72 })
      );
      group.add(cube);
      const nodeOffsets = [
        [0.59, 0.59, 0.59],
        [-0.59, 0.59, -0.59],
        [0.59, -0.59, -0.59],
        [-0.59, -0.59, 0.59],
      ];
      nodeOffsets.forEach(([x, y, z]) => {
        const node = new THREE.Mesh(new THREE.SphereGeometry(0.11, 14, 14), silverMat);
        node.position.set(x, y, z);
        cube.add(node);
      });
      parts.push({ mesh: inner, rx: -0.5, ry: 0.7 }, { mesh: cube, rx: 0.3, ry: 0.42 });
    } else if (kind === "genai") {
      // Luminous Generative Torus Knot + Floating Sparks
      const knot = new THREE.Mesh(new THREE.TorusKnotGeometry(0.58, 0.19, 84, 14), violetMat);
      group.add(knot);
      const halo = new THREE.Mesh(new THREE.TorusGeometry(1.08, 0.035, 12, 48), magentaMat);
      halo.rotation.x = 1.1;
      group.add(halo);
      parts.push({ mesh: knot, rx: 0.38, ry: 0.55 }, { mesh: halo, rx: -0.25, ry: 0.45 });
    } else if (kind === "agent") {
      // Agentic AI 6-Tool Orbital Engine
      const core = new THREE.Mesh(new THREE.SphereGeometry(0.42, 24, 24), violetMat);
      group.add(core);
      const orbitA = new THREE.Group();
      const orbitB = new THREE.Group();
      const rA = new THREE.Mesh(new THREE.TorusGeometry(1.02, 0.035, 10, 48), ringMat);
      rA.rotation.x = Math.PI * 0.42;
      orbitA.add(rA);
      const rB = new THREE.Mesh(new THREE.TorusGeometry(1.02, 0.035, 10, 48), magentaMat);
      rB.rotation.y = Math.PI * 0.42;
      rB.rotation.x = 0.6;
      orbitB.add(rB);
      for (let i = 0; i < 6; i++) {
        const sat = new THREE.Mesh(new THREE.SphereGeometry(0.11, 14, 14), i % 2 === 0 ? silverMat : magentaMat);
        const angle = (i / 6) * Math.PI * 2;
        if (i < 3) {
          sat.position.set(Math.cos(angle) * 1.02, Math.sin(angle) * 0.24, Math.sin(angle) * 1.02);
          orbitA.add(sat);
        } else {
          sat.position.set(Math.cos(angle) * 1.02, Math.sin(angle) * 0.92, Math.sin(angle) * 0.36);
          orbitB.add(sat);
        }
      }
      group.add(orbitA, orbitB);
      parts.push({ mesh: orbitA, rx: 0.25, ry: 0.65 }, { mesh: orbitB, rx: -0.35, ry: 0.45 });
    } else {
      // Teacher / Academics: 3D Ascending Metric Prisms + Orbiting Ring
      const heights = [0.55, 0.95, 1.32];
      heights.forEach((ht, idx) => {
        const mat = idx === 2 ? magentaMat : idx === 1 ? violetMat : silverMat;
        const bar = new THREE.Mesh(new THREE.BoxGeometry(0.3, ht, 0.3), mat);
        bar.position.set((idx - 1) * 0.42, ht * 0.5 - 0.55, 0);
        group.add(bar);
      });
      const orbit = new THREE.Mesh(new THREE.TorusGeometry(1.12, 0.038, 12, 48), ringMat);
      orbit.rotation.x = 1.15;
      orbit.rotation.y = 0.3;
      group.add(orbit);
      parts.push({ mesh: group, rx: 0.0, ry: 0.42 }, { mesh: orbit, rx: 0.3, ry: 0.5 });
    }

    let targetRx = 0;
    let targetRy = 0;
    let spinBoost = 0;
    let isVisible = true;

    mount.addEventListener(
      "pointermove",
      (e) => {
        const rect = mount.getBoundingClientRect();
        const nx = ((e.clientX - rect.left) / Math.max(rect.width, 1)) * 2 - 1;
        const ny = ((e.clientY - rect.top) / Math.max(rect.height, 1)) * 2 - 1;
        targetRy = nx * 0.65;
        targetRx = ny * 0.45;
      },
      { passive: true }
    );
    mount.addEventListener("pointerleave", () => {
      targetRx = 0;
      targetRy = 0;
    });
    mount.addEventListener("click", () => {
      spinBoost = 1.0;
    });

    if ("IntersectionObserver" in window) {
      const obs = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            isVisible = entry.isIntersecting;
          });
        },
        { threshold: 0.05 }
      );
      obs.observe(mount);
    }

    let lastTime = performance.now();
    let elapsed = 0;
    const animate = () => {
      window.requestAnimationFrame(animate);
      const now = performance.now();
      const dt = Math.min((now - lastTime) * 0.001, 0.05);
      lastTime = now;
      if (document.hidden || !isVisible) return;

      elapsed += dt;
      const t = elapsed;
      const reduced = REDUCED_MOTION();

      if (spinBoost > 0) spinBoost = Math.max(0, spinBoost - dt * 1.4);

      group.rotation.x += (targetRx - group.rotation.x) * 0.08;
      group.rotation.y += (targetRy + spinBoost * 1.6 - (group.rotation.y % (Math.PI * 2))) * 0.04;

      if (!reduced) {
        group.position.y = Math.sin(t * 2.1) * 0.07;
        for (const p of parts) {
          if (p.mesh !== group) {
            p.mesh.rotation.x += p.rx * dt;
            p.mesh.rotation.y += (p.ry + spinBoost * 2.4) * dt;
          } else {
            group.rotation.y += 0.35 * dt;
          }
        }
      }

      renderer.render(scene, camera);
    };

    animate();
  });
}

document.addEventListener("DOMContentLoaded", () => {
  initAmbientBackdrop();
  initPage3DEmblems();
});
