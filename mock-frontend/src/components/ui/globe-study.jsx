import { useEffect, useRef } from 'react';
import * as THREE from 'three';

/**
 * GlobeStudy — Executive 3D Visual Intelligence Globe (Coffee x Beige System)
 *
 * State-driven dynamic scaling & visual atmosphere:
 *  - IDLE:       small (~0.85), calm, low glow, slow movement
 *  - LISTENING:  medium (~1.00), attentive, subtle pulse
 *  - THINKING:   large (~1.12), focused, high atmosphere, faster rotation
 *  - SPEAKING:   very large (~1.22), rhythmic breathing, active atmosphere
 *  - SETTLING:   smooth continuous contraction back to idle (600ms–1200ms lerp curve)
 */
export default function GlobeStudy({
  mode = 'idle',
  scale = 1,
  opacity = 1,
  hue,
  saturation,
  brightness,
  className = '',
  style = {},
}) {
  const containerRef = useRef(null);
  const stateRef = useRef({ mode, scale, opacity, hue, saturation, brightness });

  // Keep stateRef updated continuously without re-initializing the WebGL canvas
  useEffect(() => {
    stateRef.current = { mode, scale, opacity, hue, saturation, brightness };
  }, [mode, scale, opacity, hue, saturation, brightness]);

  useEffect(() => {
    if (!containerRef.current) return;
    const container = containerRef.current;
    let width = container.clientWidth || 500;
    let height = container.clientHeight || 500;

    // Reduced motion accessibility check
    const prefersReducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    // 1. Scene, Camera, Renderer Setup
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 1000);
    camera.position.set(0, 0, 4.2);

    const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    container.appendChild(renderer.domElement);

    // Master Group
    const masterGroup = new THREE.Group();
    scene.add(masterGroup);

    // 2. Inner Dot-Sphere Globe
    const sphereRadius = 1.35;
    const dotsCount = 2800;
    const spherePositions = new Float32Array(dotsCount * 3);
    const sphereColors = new Float32Array(dotsCount * 3);

    for (let i = 0; i < dotsCount; i++) {
      const phi = Math.acos(1 - 2 * (i + 0.5) / dotsCount);
      const theta = Math.PI * (1 + Math.sqrt(5)) * i;

      const r = sphereRadius + (Math.random() - 0.5) * 0.04;
      const x = r * Math.sin(phi) * Math.cos(theta);
      const y = r * Math.sin(phi) * Math.sin(theta);
      const z = r * Math.cos(phi);

      spherePositions[i * 3]     = x;
      spherePositions[i * 3 + 1] = y;
      spherePositions[i * 3 + 2] = z;
    }

    const sphereGeo = new THREE.BufferGeometry();
    sphereGeo.setAttribute('position', new THREE.BufferAttribute(spherePositions, 3));
    sphereGeo.setAttribute('color', new THREE.BufferAttribute(sphereColors, 3));

    const sphereMat = new THREE.PointsMaterial({
      size: 0.038,
      vertexColors: true,
      transparent: true,
      opacity: 0.9,
      blending: THREE.NormalBlending,
    });

    const spherePoints = new THREE.Points(sphereGeo, sphereMat);
    masterGroup.add(spherePoints);

    // 3. Globe Wireframe Lat/Long Grid Rings
    const gridGroup = new THREE.Group();
    const ringMat = new THREE.LineBasicMaterial({
      color: 0x795548,
      transparent: true,
      opacity: 0.28,
    });

    for (let i = -4; i <= 4; i++) {
      const latAngle = (i / 5) * (Math.PI / 2.2);
      const r = sphereRadius * Math.cos(latAngle);
      const y = sphereRadius * Math.sin(latAngle);

      const circleGeo = new THREE.BufferGeometry();
      const circlePts = [];
      for (let j = 0; j <= 64; j++) {
        const a = (j / 64) * Math.PI * 2;
        circlePts.push(new THREE.Vector3(r * Math.cos(a), y, r * Math.sin(a)));
      }
      circleGeo.setFromPoints(circlePts);
      gridGroup.add(new THREE.Line(circleGeo, ringMat));
    }
    masterGroup.add(gridGroup);

    // 4a. Primary Orbital Data Ring
    const ring1Geo = new THREE.BufferGeometry();
    const ring1Pts = [];
    const ring1Radius = 1.75;
    for (let i = 0; i <= 100; i++) {
      const a = (i / 100) * Math.PI * 2;
      ring1Pts.push(new THREE.Vector3(Math.cos(a) * ring1Radius, 0, Math.sin(a) * ring1Radius));
    }
    ring1Geo.setFromPoints(ring1Pts);
    const ring1Mat = new THREE.LineDashedMaterial({
      color: 0xdccbb8,
      transparent: true,
      opacity: 0.55,
      dashSize: 0.15,
      gapSize: 0.08,
    });
    const ring1Mesh = new THREE.Line(ring1Geo, ring1Mat);
    ring1Mesh.computeLineDistances();
    ring1Mesh.rotation.x = Math.PI / 4.5;
    ring1Mesh.rotation.y = Math.PI / 6;
    masterGroup.add(ring1Mesh);

    // 4b. Secondary Tilted Orbital Accent Ring (enhances 3D depth)
    const ring2Geo = new THREE.BufferGeometry();
    const ring2Pts = [];
    const ring2Radius = 2.05;
    for (let i = 0; i <= 100; i++) {
      const a = (i / 100) * Math.PI * 2;
      ring2Pts.push(new THREE.Vector3(Math.cos(a) * ring2Radius, 0, Math.sin(a) * ring2Radius));
    }
    ring2Geo.setFromPoints(ring2Pts);
    const ring2Mat = new THREE.LineDashedMaterial({
      color: 0xc87a68,
      transparent: true,
      opacity: 0.35,
      dashSize: 0.20,
      gapSize: 0.12,
    });
    const ring2Mesh = new THREE.Line(ring2Geo, ring2Mat);
    ring2Mesh.computeLineDistances();
    ring2Mesh.rotation.x = -Math.PI / 3;
    ring2Mesh.rotation.z = Math.PI / 4;
    masterGroup.add(ring2Mesh);

    // 5. Outer Atmospheric Glow Particles
    const haloCount = 500;
    const haloPos = new Float32Array(haloCount * 3);
    for (let i = 0; i < haloCount; i++) {
      const r = sphereRadius * (1.1 + Math.random() * 0.55);
      const theta = Math.random() * Math.PI * 2;
      const phi = Math.acos((Math.random() * 2) - 1);
      haloPos[i * 3]     = r * Math.sin(phi) * Math.cos(theta);
      haloPos[i * 3 + 1] = r * Math.sin(phi) * Math.sin(theta);
      haloPos[i * 3 + 2] = r * Math.cos(phi);
    }
    const haloGeo = new THREE.BufferGeometry();
    haloGeo.setAttribute('position', new THREE.BufferAttribute(haloPos, 3));
    const haloMat = new THREE.PointsMaterial({
      size: 0.048,
      color: 0x795548,
      transparent: true,
      opacity: 0.45,
    });
    const haloPoints = new THREE.Points(haloGeo, haloMat);
    masterGroup.add(haloPoints);

    // Dynamic Interpolation State Variables
    let currentScaleVal = 0.85;
    let targetScaleVal = 0.85;
    let currentSpeedVal = 0.7;
    let targetSpeedVal = 0.7;

    const currentColor1 = new THREE.Color(0x795548);
    const currentColor2 = new THREE.Color(0xdccbb8);
    const targetColor1 = new THREE.Color(0x795548);
    const targetColor2 = new THREE.Color(0xdccbb8);

    // Animation Loop
    let clock = new THREE.Clock();
    let reqId;

    const animate = () => {
      reqId = requestAnimationFrame(animate);
      const delta = Math.min(clock.getDelta(), 0.1);
      const elapsedTime = clock.getElapsedTime();

      const { mode: currentMode, scale: userScale = 1, opacity: userOpacity = 1, hue: overrideHue } = stateRef.current;

      // ── Globe State Mapping System ─────────────────────────
      // IDLE:        small (~0.85), calm, slow
      // LISTENING:   medium (~1.00), attentive
      // THINKING:    large (~1.12), focused, active
      // SPEAKING:    very large (~1.22), rhythmic breathing
      // ERROR:       ~0.95
      switch (currentMode) {
        case 'speaking':
        case 'responding':
          targetScaleVal = 1.22;
          targetSpeedVal = 2.2;
          if (overrideHue === undefined) {
            targetColor1.setHex(0xc87a68); // Terracotta Warmth
            targetColor2.setHex(0xe9ded0); // Warm Beige
          }
          break;
        case 'listening':
        case 'input':
          targetScaleVal = 1.00;
          targetSpeedVal = 1.3;
          if (overrideHue === undefined) {
            targetColor1.setHex(0x4a7c59); // Sage Green
            targetColor2.setHex(0x76a784); // Mint Sage
          }
          break;
        case 'evaluating':
        case 'thinking':
        case 'processing':
          targetScaleVal = 1.12;
          targetSpeedVal = 2.6;
          if (overrideHue === undefined) {
            targetColor1.setHex(0xc88a2e); // Warm Amber Gold
            targetColor2.setHex(0xe6b563); // Soft Gold
          }
          break;
        case 'error':
          targetScaleVal = 0.95;
          targetSpeedVal = 0.6;
          if (overrideHue === undefined) {
            targetColor1.setHex(0xa04030); // Warm Rust
            targetColor2.setHex(0xdccbb8);
          }
          break;
        default: // 'idle' / ready
          targetScaleVal = 0.85;
          targetSpeedVal = 0.7;
          if (overrideHue === undefined) {
            targetColor1.setHex(0x795548); // Mocha Bronze
            targetColor2.setHex(0xdccbb8); // Warm Beige
          }
          break;
      }

      if (overrideHue !== undefined) {
        targetColor1.setHSL(overrideHue / 360, 0.5, 0.55);
        targetColor2.setHSL(overrideHue / 360, 0.3, 0.75);
      }

      // Smooth Lerp transitions (600ms - 1200ms settling curve)
      const lerpFactor = Math.min(1.0, delta * 3.8);
      currentScaleVal += (targetScaleVal - currentScaleVal) * lerpFactor;
      currentSpeedVal += (targetSpeedVal - currentSpeedVal) * lerpFactor;

      // Color lerp
      currentColor1.lerp(targetColor1, lerpFactor);
      currentColor2.lerp(targetColor2, lerpFactor);

      // Organic dual-frequency breathing wave when active
      let breathingWave = 0;
      if (!prefersReducedMotion) {
        if (currentMode === 'speaking' || currentMode === 'responding') {
          breathingWave = Math.sin(elapsedTime * 6.5) * 0.045 + Math.sin(elapsedTime * 2.8) * 0.022;
        } else if (currentMode === 'listening') {
          breathingWave = Math.sin(elapsedTime * 3.5) * 0.030;
        } else if (currentMode === 'evaluating' || currentMode === 'thinking') {
          breathingWave = Math.sin(elapsedTime * 5.0) * 0.040;
        } else {
          breathingWave = Math.sin(elapsedTime * 1.5) * 0.015;
        }
      }

      // Compute responsive base scaling from container size
      const minDim = Math.min(width, height);
      const responsiveFactor = minDim < 360 ? 0.85 : minDim < 480 ? 0.95 : 1.0;

      // Apply master group scale continuously
      const finalScale = userScale * responsiveFactor * currentScaleVal * (1 + breathingWave);
      masterGroup.scale.setScalar(finalScale);

      // Update materials & vertex colors
      sphereMat.opacity = 0.9 * userOpacity;
      ringMat.color.copy(currentColor1);
      ringMat.opacity = 0.28 * userOpacity;
      ring1Mat.color.copy(currentColor2);
      ring2Mat.color.copy(currentColor1);
      haloMat.color.copy(currentColor1);
      haloMat.opacity = (0.35 + (currentScaleVal - 0.85) * 0.3) * userOpacity;

      // Update dot sphere gradient colors dynamically
      const colorAttr = sphereGeo.attributes.color;
      const posArray = sphereGeo.attributes.position.array;
      for (let i = 0; i < dotsCount; i++) {
        const y = posArray[i * 3 + 1];
        const mixRatio = (y + sphereRadius) / (2 * sphereRadius);
        const c = currentColor1.clone().lerp(currentColor2, mixRatio);
        colorAttr.setXYZ(i, c.r, c.g, c.b);
      }
      colorAttr.needsUpdate = true;

      // Rotations
      const rotDelta = delta * (prefersReducedMotion ? 0.05 : currentSpeedVal);
      spherePoints.rotation.y += rotDelta * 0.18;
      gridGroup.rotation.y += rotDelta * 0.18;
      haloPoints.rotation.y -= rotDelta * 0.12;
      ring1Mesh.rotation.z += rotDelta * 0.25;
      ring2Mesh.rotation.x += rotDelta * 0.18;

      if (currentMode === 'evaluating' || currentMode === 'thinking' || currentMode === 'processing') {
        spherePoints.rotation.x += rotDelta * 0.15;
        ring1Mesh.rotation.x += rotDelta * 0.35;
      }

      renderer.render(scene, camera);
    };

    animate();

    const handleResize = () => {
      if (!container) return;
      width = container.clientWidth || 500;
      height = container.clientHeight || 500;
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
      renderer.setSize(width, height);
    };

    window.addEventListener('resize', handleResize);

    return () => {
      cancelAnimationFrame(reqId);
      window.removeEventListener('resize', handleResize);
      renderer.dispose();
      if (container.contains(renderer.domElement)) {
        container.removeChild(renderer.domElement);
      }
    };
  }, []);

  return (
    <div
      ref={containerRef}
      className={`globe-study-container ${className}`}
      style={{
        width: '100%',
        height: '100%',
        position: 'relative',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        ...style,
      }}
    />
  );
}

