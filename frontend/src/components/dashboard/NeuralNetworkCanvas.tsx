import { useMemo, useRef } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import * as THREE from "three";

function NeuralCoreMesh() {
  const groupRef = useRef<THREE.Group>(null);
  const ringRef = useRef<THREE.Mesh>(null);

  const nodes = useMemo(() => {
    const pts: Array<[number, number, number]> = [];
    const count = 9;
    for (let i = 0; i < count; i++) {
      const phi = Math.acos(-1 + (2 * i) / count);
      const theta = Math.sqrt(count * Math.PI) * phi;
      pts.push([
        1.7 * Math.cos(theta) * Math.sin(phi),
        1.7 * Math.sin(theta) * Math.sin(phi),
        1.7 * Math.cos(phi),
      ]);
    }
    return pts;
  }, []);

  useFrame((state) => {
    const t = state.clock.getElapsedTime();
    if (groupRef.current) {
      groupRef.current.rotation.y = t * 0.22;
      groupRef.current.rotation.x = Math.sin(t * 0.3) * 0.15;
    }
    if (ringRef.current) {
      ringRef.current.rotation.z = -t * 0.35;
    }
  });

  return (
    <group ref={groupRef}>
      <mesh>
        <icosahedronGeometry args={[0.72, 1]} />
        <meshStandardMaterial
          color="#3b82f6"
          emissive="#4f46e5"
          emissiveIntensity={0.75}
          wireframe
        />
      </mesh>
      <mesh ref={ringRef} rotation={[Math.PI / 3, 0, 0]}>
        <torusGeometry args={[1.35, 0.018, 16, 80]} />
        <meshStandardMaterial
          color="#22d3ee"
          emissive="#22d3ee"
          emissiveIntensity={0.8}
        />
      </mesh>
      {nodes.map((pos, idx) => (
        <mesh key={idx} position={pos}>
          <sphereGeometry args={[0.09, 16, 16]} />
          <meshStandardMaterial
            color={idx % 2 === 0 ? "#22d3ee" : "#a78bfa"}
            emissive={idx % 2 === 0 ? "#22d3ee" : "#8b5cf6"}
            emissiveIntensity={0.9}
          />
        </mesh>
      ))}
    </group>
  );
}

export function NeuralNetworkCanvas({ className = "h-72 w-full" }: { className?: string }) {
  const canRenderWebGL = useMemo(() => {
    try {
      const canvas = document.createElement("canvas");
      return Boolean(canvas.getContext("webgl") || canvas.getContext("webgl2"));
    } catch {
      return false;
    }
  }, []);

  if (!canRenderWebGL) {
    return (
      <div className={`${className} flex items-center justify-center rounded-2xl bg-midnight-900/60 border border-slate-800`}>
        <div className="h-32 w-32 rounded-full border border-cyan-400/40 bg-gradient-to-tr from-blue-600/20 to-violet-600/20 shadow-glow" />
      </div>
    );
  }

  return (
    <div className={className} aria-label="NEXORA AI Neural Network Visualization">
      <Canvas camera={{ position: [0, 0, 4.4], fov: 45 }}>
        <ambientLight intensity={0.6} />
        <pointLight position={[5, 5, 5]} intensity={1.5} color="#3b82f6" />
        <pointLight position={[-5, -4, 3]} intensity={1.1} color="#8b5cf6" />
        <NeuralCoreMesh />
      </Canvas>
    </div>
  );
}
