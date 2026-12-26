/**
 * SmartLearn AI — Original Interactive 3D Robot Mascot (Three.js WebGL)
 *
 * Features:
 * - Articulated body -> neck -> head -> visor -> independent left/right eyes & pupils
 * - Smooth interpolated cursor & touch gaze tracking (bounded yaw/pitch, neutral return)
 * - Natural randomized blinking, gentle idle float, breathing chest glow & friendly wave
 * - Raycasting hover cursor feedback + cheerful interactive greeting on click/tap
 * - Reduced-motion, IntersectionObserver viewport pause, visibility pause & WebGL fallback
 */

import * as THREE from "../vendor/three/three.module.js";

function clamp(val, min, max) {
  return Math.max(min, Math.min(max, val));
}

function lerp(a, b, t) {
  return a + (b - a) * t;
}

function initAllRobots() {
  const mounts = document.querySelectorAll("[data-smartlearn-robot]");
  mounts.forEach((mount) => createSmartLearnRobot(mount));
}

function showFallback(mount) {
  const fallback = mount.querySelector("[data-robot-fallback]");
  if (fallback) {
    fallback.classList.remove("hidden");
  }
}

function createSmartLearnRobot(mount) {
  const mode = mount.getAttribute("data-robot-mode") || "hero";
  const isCompact = mode === "compact";
  const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const isNarrow = window.innerWidth < 768;

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({
      antialias: true,
      alpha: true,
      powerPreference: isCompact || isNarrow ? "low-power" : "high-performance",
    });
  } catch {
    showFallback(mount);
    return;
  }

  const maxDpr = isCompact || isNarrow ? 1.35 : 1.75;
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, maxDpr));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;
  renderer.shadowMap.enabled = !isCompact;
  renderer.shadowMap.type = THREE.PCFShadowMap;

  const canvas = renderer.domElement;
  canvas.style.width = "100%";
  canvas.style.height = "100%";
  canvas.style.display = "block";
  canvas.setAttribute("role", "img");
  canvas.setAttribute(
    "aria-label",
    "Interactive 3D SmartLearn AI robot buddy that follows your cursor with its head and glowing violet eyes."
  );

  // Clear fallback visibility and attach WebGL canvas
  const fallback = mount.querySelector("[data-robot-fallback]");
  if (fallback) fallback.classList.add("hidden");
  mount.appendChild(canvas);

  const scene = new THREE.Scene();

  const width = Math.max(mount.clientWidth || 420, 220);
  const height = Math.max(mount.clientHeight || 420, 220);
  const camera = new THREE.PerspectiveCamera(46, width / height, 0.1, 40);
  camera.position.set(0, 0.42, isCompact ? 4.35 : 4.65);
  camera.lookAt(0, 0.28, 0);
  renderer.setSize(width, height, false);

  // --- Studio Lighting (Midnight Purple + Violet Aura) ---
  const hemiLight = new THREE.HemisphereLight(0xf3e8ff, 0x160d29, 0.95);
  scene.add(hemiLight);

  const keyLight = new THREE.DirectionalLight(0xfff7ff, 2.25);
  keyLight.position.set(2.8, 4.2, 4.0);
  if (!isCompact) {
    keyLight.castShadow = true;
    keyLight.shadow.mapSize.set(512, 512);
  }
  scene.add(keyLight);

  const violetRim = new THREE.PointLight(0x8b5cf6, 5.2, 12);
  violetRim.position.set(-2.6, 1.4, -1.8);
  scene.add(violetRim);

  const magentaRim = new THREE.PointLight(0xe879f9, 3.6, 10);
  magentaRim.position.set(2.4, 0.5, -1.5);
  scene.add(magentaRim);

  const underGlow = new THREE.PointLight(0x6d28d9, 2.5, 6);
  underGlow.position.set(0, -1.25, 0.8);
  scene.add(underGlow);

  // --- Shared PBR Materials ---
  const whiteShellMat = new THREE.MeshPhysicalMaterial({
    color: 0xf6f4fc,
    metalness: 0.14,
    roughness: 0.2,
    clearcoat: 0.85,
    clearcoatRoughness: 0.12,
  });

  const silverMetalMat = new THREE.MeshStandardMaterial({
    color: 0xb9b4cc,
    metalness: 0.82,
    roughness: 0.24,
  });

  const darkTrimMat = new THREE.MeshStandardMaterial({
    color: 0x1b142e,
    metalness: 0.55,
    roughness: 0.35,
  });

  const visorGlassMat = new THREE.MeshPhysicalMaterial({
    color: 0x0b0716,
    metalness: 0.25,
    roughness: 0.08,
    clearcoat: 1.0,
    clearcoatRoughness: 0.04,
  });

  const violetGlowMat = new THREE.MeshStandardMaterial({
    color: 0xc084fc,
    emissive: 0x8b5cf6,
    emissiveIntensity: 2.2,
    roughness: 0.2,
  });

  const eyeIrisMat = new THREE.MeshStandardMaterial({
    color: 0xf0abfc,
    emissive: 0xc084fc,
    emissiveIntensity: 2.6,
    roughness: 0.15,
  });

  const highlightMat = new THREE.MeshBasicMaterial({ color: 0xffffff });

  // --- Root Robot Hierarchy ---
  const robotRoot = new THREE.Group();
  scene.add(robotRoot);

  // Body pivot for subtle breathing lean
  const bodyGroup = new THREE.Group();
  robotRoot.add(bodyGroup);

  // Torso (rounded tapered futuristic pod)
  const torsoGeo = new THREE.CapsuleGeometry(0.56, 0.42, 16, 28);
  const torso = new THREE.Mesh(torsoGeo, whiteShellMat);
  torso.position.y = -0.26;
  torso.scale.set(1.06, 0.96, 0.88);
  torso.castShadow = !isCompact;
  bodyGroup.add(torso);

  // Base hover thruster rim
  const baseRing = new THREE.Mesh(new THREE.TorusGeometry(0.36, 0.045, 14, 32), silverMetalMat);
  baseRing.rotation.x = Math.PI / 2;
  baseRing.position.y = -0.82;
  bodyGroup.add(baseRing);

  const thrusterGlow = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.18, 0.06, 24), violetGlowMat);
  thrusterGlow.position.y = -0.84;
  bodyGroup.add(thrusterGlow);

  // Chest badge frame + glowing AI core
  const chestPlate = new THREE.Mesh(new THREE.BoxGeometry(0.54, 0.28, 0.12), darkTrimMat);
  chestPlate.position.set(0, -0.16, 0.45);
  chestPlate.rotation.x = -0.06;
  bodyGroup.add(chestPlate);

  const chestCore = new THREE.Mesh(new THREE.CapsuleGeometry(0.055, 0.16, 8, 16), violetGlowMat);
  chestCore.rotation.z = Math.PI / 2;
  chestCore.position.set(0, -0.16, 0.51);
  bodyGroup.add(chestCore);

  // Shoulder pads + friendly articulated arms
  const leftArmPivot = new THREE.Group();
  leftArmPivot.position.set(-0.68, -0.05, 0);
  bodyGroup.add(leftArmPivot);

  const rightArmPivot = new THREE.Group();
  rightArmPivot.position.set(0.68, -0.05, 0);
  bodyGroup.add(rightArmPivot);

  const shoulderGeo = new THREE.SphereGeometry(0.14, 18, 18);
  const armGeo = new THREE.CapsuleGeometry(0.11, 0.34, 10, 18);

  const leftShoulder = new THREE.Mesh(shoulderGeo, silverMetalMat);
  leftArmPivot.add(leftShoulder);
  const leftArmMesh = new THREE.Mesh(armGeo, whiteShellMat);
  leftArmMesh.position.set(-0.04, -0.24, 0.04);
  leftArmMesh.rotation.z = -0.18;
  leftArmPivot.add(leftArmMesh);

  const rightShoulder = new THREE.Mesh(shoulderGeo, silverMetalMat);
  rightArmPivot.add(rightShoulder);
  const rightArmMesh = new THREE.Mesh(armGeo, whiteShellMat);
  rightArmMesh.position.set(0.04, -0.24, 0.04);
  rightArmMesh.rotation.z = 0.18;
  rightArmPivot.add(rightArmMesh);

  // --- Articulated Neck ---
  const neckPivot = new THREE.Group();
  neckPivot.position.set(0, 0.32, 0);
  bodyGroup.add(neckPivot);

  const neckCollar = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.28, 0.12, 24), darkTrimMat);
  neckCollar.position.y = 0.03;
  neckPivot.add(neckCollar);

  const neckPiston = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.18, 0.18, 20), silverMetalMat);
  neckPiston.position.y = 0.13;
  neckPivot.add(neckPiston);

  const neckLightRing = new THREE.Mesh(new THREE.TorusGeometry(0.24, 0.018, 10, 28), violetGlowMat);
  neckLightRing.rotation.x = Math.PI / 2;
  neckLightRing.position.y = 0.06;
  neckPivot.add(neckLightRing);

  // --- Articulated Cute Head ---
  const headPivot = new THREE.Group();
  headPivot.position.set(0, 0.24, 0);
  neckPivot.add(headPivot);

  // Rounded cute helmet shell (scaled sphere + cheek fullness)
  const headShell = new THREE.Mesh(new THREE.SphereGeometry(0.64, 32, 28), whiteShellMat);
  headShell.position.y = 0.44;
  headShell.scale.set(1.16, 0.94, 0.98);
  headShell.castShadow = !isCompact;
  headPivot.add(headShell);

  // Silver top trim crest
  const headCrest = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.07, 0.56), silverMetalMat);
  headCrest.position.set(0, 1.02, -0.02);
  headPivot.add(headCrest);

  // Recessed dark glass faceplate
  const visorBezel = new THREE.Mesh(new THREE.SphereGeometry(0.62, 28, 24), darkTrimMat);
  visorBezel.position.set(0, 0.44, 0.14);
  visorBezel.scale.set(1.02, 0.74, 0.88);
  headPivot.add(visorBezel);

  const visorScreen = new THREE.Mesh(new THREE.SphereGeometry(0.60, 28, 24), visorGlassMat);
  visorScreen.position.set(0, 0.44, 0.18);
  visorScreen.scale.set(0.98, 0.7, 0.86);
  headPivot.add(visorScreen);

  // Ear headphones + cute twin antennas
  const earGeo = new THREE.CylinderGeometry(0.18, 0.18, 0.14, 24);
  const earAccentGeo = new THREE.TorusGeometry(0.15, 0.022, 10, 24);

  const leftEar = new THREE.Mesh(earGeo, silverMetalMat);
  leftEar.rotation.z = Math.PI / 2;
  leftEar.position.set(-0.76, 0.44, 0);
  headPivot.add(leftEar);

  const leftEarGlow = new THREE.Mesh(earAccentGeo, violetGlowMat);
  leftEarGlow.rotation.y = Math.PI / 2;
  leftEarGlow.position.set(-0.83, 0.44, 0);
  headPivot.add(leftEarGlow);

  const rightEar = new THREE.Mesh(earGeo, silverMetalMat);
  rightEar.rotation.z = Math.PI / 2;
  rightEar.position.set(0.76, 0.44, 0);
  headPivot.add(rightEar);

  const rightEarGlow = new THREE.Mesh(earAccentGeo, violetGlowMat);
  rightEarGlow.rotation.y = Math.PI / 2;
  rightEarGlow.position.set(0.83, 0.44, 0);
  headPivot.add(rightEarGlow);

  // Antenna stalks + glowing lavender orbs
  const stemGeo = new THREE.CylinderGeometry(0.022, 0.028, 0.24, 12);
  const orbGeo = new THREE.SphereGeometry(0.062, 16, 16);

  [-0.36, 0.36].forEach((xOffset, idx) => {
    const stem = new THREE.Mesh(stemGeo, silverMetalMat);
    stem.position.set(xOffset, 1.05, -0.02);
    stem.rotation.z = idx === 0 ? 0.18 : -0.18;
    headPivot.add(stem);

    const orb = new THREE.Mesh(orbGeo, idx === 0 ? violetGlowMat : eyeIrisMat);
    orb.position.set(xOffset * 1.13, 1.18, -0.02);
    headPivot.add(orb);
  });

  // --- Expressive Independent Eyes (Curved nicely onto visor front) ---
  const leftEyeGroup = new THREE.Group();
  leftEyeGroup.position.set(-0.22, 0.48, 0.66);
  headPivot.add(leftEyeGroup);

  const rightEyeGroup = new THREE.Group();
  rightEyeGroup.position.set(0.22, 0.48, 0.66);
  headPivot.add(rightEyeGroup);

  function buildEye(parentGroup) {
    const outer = new THREE.Mesh(new THREE.CapsuleGeometry(0.088, 0.055, 10, 18), violetGlowMat);
    outer.scale.set(1.0, 1.0, 0.55);
    parentGroup.add(outer);

    const iris = new THREE.Mesh(new THREE.SphereGeometry(0.055, 16, 16), eyeIrisMat);
    iris.position.set(0, 0, 0.032);
    iris.scale.set(1.0, 1.05, 0.5);
    parentGroup.add(iris);

    const glint = new THREE.Mesh(new THREE.SphereGeometry(0.022, 10, 10), highlightMat);
    glint.position.set(0.028, 0.035, 0.055);
    parentGroup.add(glint);

    return { iris, glint };
  }

  const leftEyeParts = buildEye(leftEyeGroup);
  const rightEyeParts = buildEye(rightEyeGroup);

  // Cute subtle glowing smile curve
  const smileCurve = new THREE.QuadraticBezierCurve3(
    new THREE.Vector3(-0.11, 0.30, 0.665),
    new THREE.Vector3(0, 0.255, 0.69),
    new THREE.Vector3(0.11, 0.30, 0.665)
  );
  const smileMesh = new THREE.Mesh(
    new THREE.TubeGeometry(smileCurve, 16, 0.015, 8, false),
    eyeIrisMat
  );
  headPivot.add(smileMesh);

  // --- Ambient Hero Rings & Micro Particles (Hero Only) ---
  let ringPrimary = null;
  let ringSecondary = null;
  let particlePoints = null;

  if (!isCompact) {
    const ringMat1 = new THREE.MeshBasicMaterial({
      color: 0x8b5cf6,
      transparent: true,
      opacity: 0.32,
    });
    const ringMat2 = new THREE.MeshBasicMaterial({
      color: 0xe879f9,
      transparent: true,
      opacity: 0.2,
    });

    ringPrimary = new THREE.Mesh(new THREE.TorusGeometry(1.42, 0.012, 8, 72), ringMat1);
    ringPrimary.position.y = -0.78;
    ringPrimary.rotation.x = Math.PI / 2 - 0.14;
    ringPrimary.rotation.y = 0.18;
    scene.add(ringPrimary);

    ringSecondary = new THREE.Mesh(new THREE.TorusGeometry(1.66, 0.008, 8, 72), ringMat2);
    ringSecondary.position.y = -0.78;
    ringSecondary.rotation.x = Math.PI / 2 + 0.12;
    ringSecondary.rotation.y = -0.22;
    scene.add(ringSecondary);

    const particleCount = isNarrow ? 18 : 34;
    const positions = new Float32Array(particleCount * 3);
    for (let i = 0; i < particleCount; i++) {
      const angle = (i / particleCount) * Math.PI * 2;
      const radius = 1.45 + (i % 5) * 0.22;
      positions[i * 3] = Math.cos(angle) * radius;
      positions[i * 3 + 1] = -0.8 + ((i * 0.37) % 2.3);
      positions[i * 3 + 2] = Math.sin(angle) * radius * 0.75;
    }
    const particleGeo = new THREE.BufferGeometry();
    particleGeo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
    const particleMat = new THREE.PointsMaterial({
      color: 0xc084fc,
      size: 0.045,
      transparent: true,
      opacity: 0.7,
    });
    particlePoints = new THREE.Points(particleGeo, particleMat);
    scene.add(particlePoints);
  }

  // --- Cursor, Touch & Wave State ---
  const state = {
    ready: true,
    mode,
    targetX: 0,
    targetY: 0,
    smoothX: 0,
    smoothY: 0,
    pointerActive: false,
    blinkScale: 1,
    blinkPhase: 0,
    nextBlinkAt: 2.2,
    blinkCount: 0,
    waveTimer: 0,
    isPaused: false,
    headYaw: 0,
    headPitch: 0,
    neckYaw: 0,
    eyeOffsetX: 0,
    eyeOffsetY: 0,
  };
  mount.__robotState = state;
  if (!isCompact) {
    window.__SMARTLEARN_ROBOT__ = state;
  }

  const raycaster = new THREE.Raycaster();
  const pointerNDC = new THREE.Vector2(99, 99);
  const trackedGroupTargets = [headShell, visorScreen, torso];

  function updateTargetFromClient(clientX, clientY) {
    const rect = canvas.getBoundingClientRect();
    if (!rect.width || !rect.height) return;

    // Normalize across a comfortable interaction zone around the robot
    const centerX = rect.left + rect.width / 2;
    const centerY = rect.top + rect.height / 2;
    const spanX = Math.max(rect.width * 0.95, window.innerWidth * 0.42);
    const spanY = Math.max(rect.height * 0.85, window.innerHeight * 0.38);

    state.targetX = clamp((clientX - centerX) / spanX, -1, 1);
    state.targetY = clamp((centerY - clientY) / spanY, -1, 1);
    state.pointerActive = true;

    pointerNDC.x = ((clientX - rect.left) / rect.width) * 2 - 1;
    pointerNDC.y = -((clientY - rect.top) / rect.height) * 2 + 1;
  }

  // Hero container scope for natural return when leaving hero area
  const scopeEl = mount.closest("[data-robot-scope]") || document;

  const onMouseMove = (e) => {
    updateTargetFromClient(e.clientX, e.clientY);
  };

  const onScopeLeave = () => {
    state.pointerActive = false;
    state.targetX = 0;
    state.targetY = 0;
    pointerNDC.set(99, 99);
    canvas.style.cursor = "grab";
  };

  const onTouchStart = (e) => {
    if (e.touches && e.touches[0]) {
      updateTargetFromClient(e.touches[0].clientX, e.touches[0].clientY);
      state.waveTimer = 1.2;
    }
  };

  const onTouchMove = (e) => {
    if (e.touches && e.touches[0]) {
      updateTargetFromClient(e.touches[0].clientX, e.touches[0].clientY);
    }
  };

  const onClickRobot = () => {
    state.waveTimer = 1.35;
    state.blinkPhase = 0.001;
  };

  scopeEl.addEventListener("mousemove", onMouseMove, { passive: true });
  scopeEl.addEventListener("mouseleave", onScopeLeave);
  window.addEventListener("blur", onScopeLeave);
  canvas.addEventListener("touchstart", onTouchStart, { passive: true });
  canvas.addEventListener("touchmove", onTouchMove, { passive: true });
  canvas.addEventListener("click", onClickRobot);

  // ResizeObserver keeps aspect ratio crisp across desktop, tablet, and mobile
  const onResize = () => {
    const w = Math.max(mount.clientWidth || 300, 180);
    const h = Math.max(mount.clientHeight || 300, 180);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h, false);
  };

  let resizeObserver = null;
  if ("ResizeObserver" in window) {
    resizeObserver = new ResizeObserver(onResize);
    resizeObserver.observe(mount);
  } else {
    window.addEventListener("resize", onResize, { passive: true });
  }

  // Pause rendering when tab hidden or canvas scrolled off-screen
  let isVisible = true;
  let rafId = null;

  const updatePauseState = () => {
    state.isPaused = document.hidden || !isVisible;
    if (!state.isPaused && rafId === null) {
      lastTime = performance.now();
      rafId = requestAnimationFrame(animate);
    }
  };

  let io = null;
  if ("IntersectionObserver" in window) {
    io = new IntersectionObserver(
      (entries) => {
        isVisible = entries[0] ? entries[0].isIntersecting : true;
        updatePauseState();
      },
      { threshold: 0.05 }
    );
    io.observe(mount);
  }
  document.addEventListener("visibilitychange", updatePauseState);

  // --- Animation Loop ---
  let elapsed = 0;
  let lastTime = performance.now();

  function animate(now) {
    if (state.isPaused) {
      rafId = null;
      return;
    }

    const dt = Math.min((now - lastTime) / 1000, 0.05);
    lastTime = now;
    elapsed += dt;

    // 1. Smoothly interpolate gaze coordinates (gentle exponential damping)
    const lerpFactor = prefersReducedMotion ? 0.25 : clamp(1 - Math.exp(-8.5 * dt), 0.04, 0.35);
    state.smoothX = lerp(state.smoothX, state.targetX, lerpFactor);
    state.smoothY = lerp(state.smoothY, state.targetY, lerpFactor);

    // Subtle curious idle sway when user is not actively moving cursor
    const idleYaw = !state.pointerActive && !prefersReducedMotion ? Math.sin(elapsed * 0.85) * 0.08 : 0;
    const idlePitch = !state.pointerActive && !prefersReducedMotion ? Math.sin(elapsed * 0.55) * 0.04 : 0;

    // Apply realistic angle limits (mouse left -> turn left, mouse up -> pitch up)
    const totalYaw = clamp(state.smoothX * 0.52 + idleYaw, -0.58, 0.58);
    const totalPitch = clamp(-state.smoothY * 0.34 + idlePitch, -0.38, 0.38);

    headPivot.rotation.y = totalYaw * 0.65;
    headPivot.rotation.x = totalPitch * 0.7;
    neckPivot.rotation.y = totalYaw * 0.35;
    neckPivot.rotation.x = totalPitch * 0.3;
    bodyGroup.rotation.y = totalYaw * 0.14;
    bodyGroup.rotation.x = totalPitch * 0.08;

    state.headYaw = Number(headPivot.rotation.y.toFixed(4));
    state.headPitch = Number(headPivot.rotation.x.toFixed(4));
    state.neckYaw = Number(neckPivot.rotation.y.toFixed(4));

    // 2. Independent eye/pupil gaze tracking inside visor
    const eyeShiftX = clamp(state.smoothX * 0.045, -0.05, 0.05);
    const eyeShiftY = clamp(state.smoothY * 0.032, -0.035, 0.035);
    state.eyeOffsetX = Number(eyeShiftX.toFixed(4));
    state.eyeOffsetY = Number(eyeShiftY.toFixed(4));

    leftEyeParts.iris.position.x = eyeShiftX;
    leftEyeParts.iris.position.y = eyeShiftY;
    rightEyeParts.iris.position.x = eyeShiftX;
    rightEyeParts.iris.position.y = eyeShiftY;

    leftEyeParts.glint.position.x = 0.024 + eyeShiftX * 0.85;
    leftEyeParts.glint.position.y = 0.032 + eyeShiftY * 0.85;
    rightEyeParts.glint.position.x = 0.024 + eyeShiftX * 0.85;
    rightEyeParts.glint.position.y = 0.032 + eyeShiftY * 0.85;

    // 3. Natural blinking cycle
    if (elapsed >= state.nextBlinkAt && state.blinkPhase === 0) {
      state.blinkPhase = 0.001;
      state.blinkCount += 1;
    }
    if (state.blinkPhase > 0) {
      state.blinkPhase += dt * 7.2;
      if (state.blinkPhase >= 1) {
        state.blinkPhase = 0;
        state.blinkScale = 1;
        state.nextBlinkAt = elapsed + 2.4 + (state.blinkCount % 3) * 1.1;
      } else {
        // Smooth close-and-open dip
        state.blinkScale = Math.max(0.08, Math.abs(Math.cos(state.blinkPhase * Math.PI)));
      }
      leftEyeGroup.scale.y = state.blinkScale;
      rightEyeGroup.scale.y = state.blinkScale;
    }

    // 4. Gentle idle float, breathing core, and friendly wave on click
    if (!prefersReducedMotion) {
      robotRoot.position.y = Math.sin(elapsed * 1.9) * 0.065;
      const pulse = 1.9 + Math.sin(elapsed * 2.6) * 0.35;
      violetGlowMat.emissiveIntensity = pulse;
      chestCore.scale.setScalar(1 + Math.sin(elapsed * 2.6) * 0.05);

      if (ringPrimary && ringSecondary) {
        ringPrimary.rotation.z = elapsed * 0.35;
        ringSecondary.rotation.z = -elapsed * 0.24;
      }
      if (particlePoints) {
        particlePoints.rotation.y = elapsed * 0.14;
      }
    }

    if (state.waveTimer > 0) {
      state.waveTimer = Math.max(0, state.waveTimer - dt);
      const waveSwing = Math.sin(elapsed * 14) * 0.35;
      rightArmPivot.rotation.z = 1.95 + waveSwing;
      rightArmPivot.rotation.x = -0.35;
      headPivot.rotation.z = 0.09;
    } else {
      const sway = prefersReducedMotion ? 0 : Math.sin(elapsed * 1.9) * 0.05;
      rightArmPivot.rotation.z = lerp(rightArmPivot.rotation.z, sway, 0.14);
      rightArmPivot.rotation.x = lerp(rightArmPivot.rotation.x, 0, 0.14);
      leftArmPivot.rotation.z = -sway;
      headPivot.rotation.z = lerp(headPivot.rotation.z, -totalYaw * 0.12, 0.12);
    }

    // 5. Raycaster hover feedback (only when pointer inside canvas)
    if (Math.abs(pointerNDC.x) <= 1 && Math.abs(pointerNDC.y) <= 1) {
      raycaster.setFromCamera(pointerNDC, camera);
      const hits = raycaster.intersectObjects(trackedGroupTargets, false);
      canvas.style.cursor = hits.length > 0 ? "pointer" : "grab";
    }

    renderer.render(scene, camera);
    rafId = requestAnimationFrame(animate);
  }

  rafId = requestAnimationFrame(animate);
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initAllRobots);
} else {
  initAllRobots();
}
