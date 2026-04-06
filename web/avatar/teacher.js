/**
 * Senku AI Teacher Avatar — Phase 1: Scene Initialization
 *
 * Sets up a basic Three.js scene with:
 *  - 500×500 transparent canvas
 *  - Perspective camera
 *  - Ambient + directional lighting
 *  - Placeholder avatar (glowing sphere + ring) to confirm rendering
 *  - Continuous render loop
 *
 * No model or lip-sync logic — that comes in later phases.
 */

import * as THREE from 'https://unpkg.com/three@0.160.0/build/three.module.js';

// ── Configuration ──────────────────────────────────────────────
const CANVAS_WIDTH = 500;
const CANVAS_HEIGHT = 500;

// ── DOM ────────────────────────────────────────────────────────
const canvas = document.getElementById('avatarCanvas');
if (!canvas) {
    throw new Error('Could not find <canvas id="avatarCanvas">');
}

// ── Renderer ───────────────────────────────────────────────────
const renderer = new THREE.WebGLRenderer({
    canvas,
    alpha: true,          // transparent background
    antialias: true,
});
renderer.setSize(CANVAS_WIDTH, CANVAS_HEIGHT);
renderer.setPixelRatio(window.devicePixelRatio);
renderer.outputColorSpace = THREE.SRGBColorSpace;

// ── Scene ──────────────────────────────────────────────────────
const scene = new THREE.Scene();
// No background colour → stays transparent thanks to alpha: true

// ── Camera ─────────────────────────────────────────────────────
const camera = new THREE.PerspectiveCamera(
    35,                              // field of view (degrees)
    CANVAS_WIDTH / CANVAS_HEIGHT,    // aspect ratio
    0.1,                             // near clipping plane
    100                              // far clipping plane
);
camera.position.set(0, 1.4, 3);     // slightly above eye-level, 3 units back
camera.lookAt(0, 1, 0);             // look at roughly chest / face height

// ── Lighting ───────────────────────────────────────────────────

// Soft overall fill so nothing is pitch-black
const ambientLight = new THREE.AmbientLight(0xffffff, 0.6);
scene.add(ambientLight);

// Key light from upper-right
const directionalLight = new THREE.DirectionalLight(0xffffff, 1.0);
directionalLight.position.set(2, 3, 4);
scene.add(directionalLight);

// Subtle fill from the left to soften shadows
const fillLight = new THREE.DirectionalLight(0xb0c4de, 0.4);
fillLight.position.set(-2, 1, 2);
scene.add(fillLight);

// ── Placeholder Avatar (will be replaced by real model in Phase 2) ──

// Glowing sphere — acts as the "head" placeholder
const sphereGeo = new THREE.SphereGeometry(0.35, 32, 32);
const sphereMat = new THREE.MeshStandardMaterial({
    color: 0x667eea,
    emissive: 0x334488,
    emissiveIntensity: 0.5,
    roughness: 0.3,
    metalness: 0.2,
});
const sphere = new THREE.Mesh(sphereGeo, sphereMat);
sphere.position.set(0, 1.2, 0);
scene.add(sphere);

// Orbit ring around the sphere
const ringGeo = new THREE.TorusGeometry(0.55, 0.02, 16, 100);
const ringMat = new THREE.MeshStandardMaterial({
    color: 0x764ba2,
    emissive: 0x764ba2,
    emissiveIntensity: 0.8,
    roughness: 0.2,
    metalness: 0.5,
});
const ring = new THREE.Mesh(ringGeo, ringMat);
ring.position.set(0, 1.2, 0);
ring.rotation.x = Math.PI / 3;   // tilt the ring
scene.add(ring);

// Small floating particles around the avatar
const particleGroup = new THREE.Group();
const particleGeo = new THREE.SphereGeometry(0.04, 8, 8);
const particleMat = new THREE.MeshStandardMaterial({
    color: 0x00f2fe,
    emissive: 0x00f2fe,
    emissiveIntensity: 1.0,
});
for (let i = 0; i < 6; i++) {
    const p = new THREE.Mesh(particleGeo, particleMat);
    const angle = (i / 6) * Math.PI * 2;
    p.position.set(
        Math.cos(angle) * 0.8,
        1.2 + Math.sin(angle * 2) * 0.2,
        Math.sin(angle) * 0.8,
    );
    particleGroup.add(p);
}
scene.add(particleGroup);

// ── Render Loop ────────────────────────────────────────────────
const clock = new THREE.Clock();

function animate() {
    requestAnimationFrame(animate);

    const elapsed = clock.getElapsedTime();

    // Gentle bob on the sphere
    sphere.position.y = 1.2 + Math.sin(elapsed * 1.5) * 0.05;

    // Spin the ring slowly
    ring.rotation.z = elapsed * 0.6;

    // Orbit particles
    particleGroup.rotation.y = elapsed * 0.4;
    particleGroup.children.forEach((p, i) => {
        p.position.y = 1.2 + Math.sin(elapsed * 2 + i) * 0.15;
    });

    renderer.render(scene, camera);
}

animate();

console.log('✅ Senku avatar scene initialised (Phase 1)');

// ── Exports (for later phases) ─────────────────────────────────
export { scene, camera, renderer };
