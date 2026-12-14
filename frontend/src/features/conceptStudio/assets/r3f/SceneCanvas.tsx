import { Canvas } from "@react-three/fiber";
import { ContactShadows, OrbitControls } from "@react-three/drei";
import type { ReactNode } from "react";

/** Optional 3D host. Local lights only — no remote HDRI (Docker-friendly). */
export default function SceneCanvas({
  children,
  cameraPosition = [4.2, 3.2, 5.2],
}: {
  children: ReactNode;
  cameraPosition?: [number, number, number];
}) {
  return (
    <div className="h-full w-full bg-[#F0FDF4]">
      <Canvas
        dpr={[1, 1.75]}
        camera={{ position: cameraPosition, fov: 42, near: 0.1, far: 80 }}
        gl={{ antialias: true, alpha: true }}
      >
        <color attach="background" args={["#F0FDF4"]} />
        <ambientLight intensity={0.9} />
        <directionalLight position={[6, 10, 4]} intensity={1.4} castShadow />
        <hemisphereLight args={["#F0FDF4", "#A8A29E", 0.55]} />
        {children}
        <ContactShadows position={[0, -0.01, 0]} opacity={0.35} scale={18} blur={2.4} />
        <OrbitControls enablePan={false} minPolarAngle={0.7} maxPolarAngle={1.4} minDistance={3} maxDistance={10} />
      </Canvas>
    </div>
  );
}
