import { Html, useGLTF } from "@react-three/drei";
import { Suspense, useMemo } from "react";
import SceneCanvas from "./SceneCanvas";
import type { Picture } from "../shared/iso";
import { picNumber, picString } from "../shared/iso";

function Rack({
  position,
  hot,
  label,
}: {
  position: [number, number, number];
  hot: boolean;
  label: string;
}) {
  const { scene } = useGLTF("/concept-studio/models/server-rack.glb");
  const clone = useMemo(() => scene.clone(true), [scene]);
  return (
    <group position={position} scale={1.15}>
      <primitive object={clone} />
      {hot && (
        <mesh position={[0, 1.1, 0.4]}>
          <sphereGeometry args={[0.08, 12, 12]} />
          <meshStandardMaterial color="#FACC15" emissive="#FACC15" emissiveIntensity={2} />
        </mesh>
      )}
      <Html position={[0, 2.15, 0]} center distanceFactor={8}>
        <div className="rounded bg-[#166534] px-2 py-1 text-xs font-semibold text-white">{label}</div>
      </Html>
    </group>
  );
}

function Balancer({ hot }: { hot: boolean }) {
  return (
    <group position={[-2.4, 0.35, 0]}>
      <mesh castShadow>
        <boxGeometry args={[1.4, 0.7, 1.1]} />
        <meshStandardMaterial color={hot ? "#FACC15" : "#166534"} roughness={0.45} metalness={0.15} />
      </mesh>
      <Html position={[0, 0.7, 0]} center distanceFactor={8}>
        <div className="rounded bg-black/80 px-2 py-1 text-xs font-semibold text-[#FACC15]">Load balancer</div>
      </Html>
    </group>
  );
}

useGLTF.preload("/concept-studio/models/server-rack.glb");

export default function DataCentreWorld({ picture, progress }: { picture: Picture; progress: number }) {
  const replicas = Math.max(2, Math.min(4, picNumber(picture, "replicas", 3)));
  const active = picNumber(picture, "active", Math.floor(progress * replicas));
  const title = picString(picture, "title", "Load balancer");

  return (
    <div className="relative h-full w-full">
      <p className="pointer-events-none absolute left-4 top-3 z-10 text-lg font-semibold text-[#166534]">{title}</p>
      <p className="pointer-events-none absolute bottom-4 left-4 z-10 max-w-xl text-sm text-[#111111]">
        {picString(picture, "caption", "Requests fan out to healthy racks.")}
      </p>
      <SceneCanvas cameraPosition={[5.5, 3.4, 6.2]}>
        <Suspense fallback={null}>
          <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
            <circleGeometry args={[8, 48]} />
            <meshStandardMaterial color="#E7E5E4" />
          </mesh>
          <Balancer hot />
          {Array.from({ length: replicas }, (_, index) => (
            <Rack
              key={index}
              position={[0.8 + index * 1.7, 0, index % 2 === 0 ? 0.2 : -0.5]}
              hot={index === active}
              label={`replica ${index + 1}`}
            />
          ))}
          <mesh position={[-2.4 + progress * (1.6 + active * 1.2), 1.1, 0]}>
            <boxGeometry args={[0.28, 0.14, 0.2]} />
            <meshStandardMaterial color="#FACC15" emissive="#FACC15" emissiveIntensity={1.2} />
          </mesh>
        </Suspense>
      </SceneCanvas>
    </div>
  );
}
