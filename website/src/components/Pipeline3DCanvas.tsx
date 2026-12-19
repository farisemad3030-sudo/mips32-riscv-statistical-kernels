import { useEffect, useRef } from "react";
import * as THREE from "three";

interface Pipeline3DCanvasProps {
  activeStage: number;
  onSelectStage: (idx: number) => void;
  paused: boolean;
  resetNonce: number;
}

export default function Pipeline3DCanvas({
  activeStage,
  onSelectStage,
  paused,
  resetNonce,
}: Pipeline3DCanvasProps) {
  const hostRef = useRef<HTMLDivElement>(null);
  const pausedRef = useRef(paused);
  const activeRef = useRef(activeStage);

  pausedRef.current = paused;
  activeRef.current = activeStage;

  useEffect(() => {
    const host = hostRef.current;
    if (!host) return;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#070b14");

    const w = host.clientWidth || 560;
    const h = host.clientHeight || 310;
    const camera = new THREE.PerspectiveCamera(42, w / h, 0.1, 100);
    camera.position.set(0, 2.3, 8.2);
    camera.lookAt(0, 0, 0);

    const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.5));
    renderer.setSize(w, h);
    host.appendChild(renderer.domElement);

    const ambient = new THREE.AmbientLight("#cbd5e1", 0.9);
    const keyLight = new THREE.DirectionalLight("#38bdf8", 1.5);
    keyLight.position.set(4, 6, 5);
    const fillLight = new THREE.DirectionalLight("#2dd4bf", 1.0);
    fillLight.position.set(-5, 3, -3);
    scene.add(ambient, keyLight, fillLight);

    const root = new THREE.Group();
    scene.add(root);

    // Subtle ground grid
    const grid = new THREE.GridHelper(12, 16, "#1e293b", "#0f172a");
    grid.position.y = -1.1;
    root.add(grid);

    // 5 Pipeline Stage Blocks (IF, ID, EX+COP1, MEM+L1D, WB)
    const stageColors = ["#38bdf8", "#38bdf8", "#2dd4bf", "#2dd4bf", "#22c55e"];
    const stageMeshes: THREE.Mesh[] = [];
    const xs = [-3.2, -1.6, 0.0, 1.6, 3.2];

    xs.forEach((x, idx) => {
      const height = idx === 2 ? 1.55 : idx === 3 ? 1.4 : 1.15;
      const geo = new THREE.BoxGeometry(1.05, height, 1.1);
      const mat = new THREE.MeshStandardMaterial({
        color: "#0f172a",
        emissive: stageColors[idx],
        emissiveIntensity: idx === activeRef.current ? 0.38 : 0.1,
        metalness: 0.35,
        roughness: 0.4,
      });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.position.set(x, height / 2 - 0.8, 0);
      mesh.userData.stageIndex = idx;

      const edges = new THREE.EdgesGeometry(geo);
      const line = new THREE.LineSegments(
        edges,
        new THREE.LineBasicMaterial({ color: stageColors[idx] })
      );
      mesh.add(line);
      root.add(mesh);
      stageMeshes.push(mesh);
    });

    // Inter-stage data bus rails
    const railGeo = new THREE.BoxGeometry(6.8, 0.05, 0.08);
    const railMat = new THREE.MeshBasicMaterial({ color: "#1e293b" });
    const rail = new THREE.Mesh(railGeo, railMat);
    rail.position.set(0, 0.05, 0.65);
    root.add(rail);

    // Floating COP1 + L1D cache side blocks behind EX & MEM
    const copGeo = new THREE.BoxGeometry(1.15, 0.55, 0.75);
    const copMat = new THREE.MeshStandardMaterial({
      color: "#111b30",
      emissive: "#2dd4bf",
      emissiveIntensity: 0.25,
      metalness: 0.4,
      roughness: 0.35,
    });
    const copUnit = new THREE.Mesh(copGeo, copMat);
    copUnit.position.set(0.0, 0.4, -1.25);
    copUnit.add(new THREE.LineSegments(new THREE.EdgesGeometry(copGeo), new THREE.LineBasicMaterial({ color: "#2dd4bf" })));
    root.add(copUnit);

    const l1Unit = new THREE.Mesh(copGeo, copMat.clone());
    l1Unit.position.set(1.6, 0.3, -1.25);
    l1Unit.add(new THREE.LineSegments(new THREE.EdgesGeometry(copGeo), new THREE.LineBasicMaterial({ color: "#38bdf8" })));
    root.add(l1Unit);

    // Instruction flow packets traveling along datapath
    const packets: THREE.Mesh[] = [];
    const pktGeo = new THREE.SphereGeometry(0.11, 16, 16);
    for (let i = 0; i < 4; i++) {
      const pMat = new THREE.MeshBasicMaterial({ color: i % 2 === 0 ? "#38bdf8" : "#2dd4bf" });
      const pkt = new THREE.Mesh(pktGeo, pMat);
      pkt.userData.phase = i * 0.25;
      root.add(pkt);
      packets.push(pkt);
    }

    let targetRotX = 0.08;
    let targetRotY = -0.15;
    if (resetNonce >= 0) {
      targetRotX = 0.08;
      targetRotY = -0.15;
    }

    const onPointerMove = (e: PointerEvent) => {
      const rect = renderer.domElement.getBoundingClientRect();
      const nx = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      const ny = ((e.clientY - rect.top) / rect.height) * 2 - 1;
      targetRotY = nx * 0.28 - 0.12;
      targetRotX = ny * 0.14 + 0.08;
    };

    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    const onClick = (e: MouseEvent) => {
      const rect = renderer.domElement.getBoundingClientRect();
      pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const hits = raycaster.intersectObjects(stageMeshes, false);
      if (hits.length > 0) {
        const idx = hits[0].object.userData.stageIndex;
        if (typeof idx === "number") onSelectStage(idx);
      }
    };

    renderer.domElement.addEventListener("pointermove", onPointerMove);
    renderer.domElement.addEventListener("click", onClick);

    const onResize = () => {
      if (!host) return;
      const nw = host.clientWidth || 560;
      const nh = host.clientHeight || 310;
      camera.aspect = nw / nh;
      camera.updateProjectionMatrix();
      renderer.setSize(nw, nh);
    };
    window.addEventListener("resize", onResize);

    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let raf = 0;
    let t = 0;

    const animate = () => {
      raf = requestAnimationFrame(animate);
      if (!pausedRef.current && !reducedMotion) {
        t += 0.008;
      }
      root.rotation.y += (targetRotY - root.rotation.y) * 0.07;
      root.rotation.x += (targetRotX - root.rotation.x) * 0.07;

      stageMeshes.forEach((m, i) => {
        const mat = m.material as THREE.MeshStandardMaterial;
        const isSel = i === activeRef.current;
        mat.emissiveIntensity = isSel ? 0.48 : 0.12;
        const scale = isSel ? 1.04 : 1.0;
        m.scale.set(scale, scale, scale);
      });

      packets.forEach((pkt) => {
        const u = ((t + pkt.userData.phase) % 1 + 1) % 1;
        pkt.position.set(-3.4 + u * 6.8, 0.08 + Math.sin(u * Math.PI * 5) * 0.08, 0.65);
      });

      renderer.render(scene, camera);
    };
    animate();

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("resize", onResize);
      renderer.domElement.removeEventListener("pointermove", onPointerMove);
      renderer.domElement.removeEventListener("click", onClick);
      renderer.dispose();
      if (host.contains(renderer.domElement)) host.removeChild(renderer.domElement);
    };
  }, [onSelectStage, resetNonce]);

  return <div ref={hostRef} className="h-full w-full cursor-pointer" />;
}
