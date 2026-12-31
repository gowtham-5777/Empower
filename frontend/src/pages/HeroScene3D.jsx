import { Canvas, useFrame, useThree } from "@react-three/fiber";
import {
  QuadraticBezierLine,
  Sparkles,
  Environment,
  Lightformer,
  ContactShadows,
  Float,
} from "@react-three/drei";
import { useRef, useEffect, useState } from "react";
import {
  AgXToneMapping,
  MathUtils,
  Vector3,
  QuadraticBezierCurve3,
} from "three";

function Orbit({ a, b, active }) {
  const dot = useRef();
  const mid = a.clone().lerp(b, 0.5);
  mid.y += 0.85;
  mid.z += 1.6;
  const path = new QuadraticBezierCurve3(a, mid, b);
  useFrame(({ clock }) =>
    path.getPoint(
      (clock.elapsedTime * 0.23 + Math.abs(a.x)) % 1,
      dot.current.position,
    ),
  );
  return (
    <>
      <QuadraticBezierLine
        start={a}
        end={b}
        mid={mid}
        color={active ? "#65ffda" : "#9797ff"}
        lineWidth={active ? 2 : 1}
      />
      <mesh ref={dot}>
        <sphereGeometry args={[0.044, 12, 12]} />
        <meshBasicMaterial color="#bcfff7" />
      </mesh>
    </>
  );
}

function Network({ nodes, selected, choose, failed, ready }) {
  const globe = useRef();
  const { gl } = useThree();
  useEffect(() => {
    const canvas = gl.domElement;
    canvas.addEventListener("webglcontextlost", failed);
    ready();
    return () => canvas.removeEventListener("webglcontextlost", failed);
  }, [gl, failed, ready]);
  useFrame(({ clock, pointer }, delta) => {
    globe.current.rotation.y = MathUtils.damp(
      globe.current.rotation.y,
      pointer.x * 0.36,
      4,
      delta,
    );
    globe.current.rotation.x = MathUtils.damp(
      globe.current.rotation.x,
      0.3 + pointer.y * 0.24,
      4,
      delta,
    );
  });
  const points = nodes.map(
    ({ xy: [x, y] }) => new Vector3((x - 50) / 10, (50 - y) / 10, 4),
  );
  return (
    <>
      <Environment resolution={64}>
        <Lightformer
          position={[0, 6, 0]}
          rotation-x={Math.PI / 2}
          intensity={4}
          scale={[10, 3, 1]}
        />
        <Lightformer
          position={[-6, 1, -2]}
          rotation-y={Math.PI / 2}
          color="#88ccff"
          intensity={6}
          scale={[4, 9, 1]}
        />
      </Environment>
      <ContactShadows
        position={[0, -4.35, 0]}
        opacity={0.55}
        blur={2.5}
        scale={14}
        far={10}
        frames={1}
      />
      <ambientLight intensity={1} />
      <directionalLight position={[-3, 6, 6]} intensity={3} />
      <Float speed={1.2} rotationIntensity={0.14} floatIntensity={0.32}>
        <group ref={globe}>
          <mesh>
            <sphereGeometry args={[4.22, 48, 32]} />
            <meshStandardMaterial color="#222064" roughness={0.65} />
          </mesh>
          <mesh>
            <sphereGeometry args={[4.24, 36, 24]} />
            <meshBasicMaterial
              wireframe
              transparent
              opacity={0.16}
              color="#adaaff"
            />
          </mesh>
        </group>
      </Float>
      <Sparkles count={140} size={2} scale={10} color="#c6caff" />
      {points.map((p, i) => {
        const active = nodes[i].id === selected;
        return (
          <group key={i}>
            <Orbit a={p} b={points[(i + 1) % points.length]} active={active} />
            <group
              onPointerOver={(e) => {
                choose(nodes[i].id);
                e.target.style.cursor = "pointer";
              }}
              onPointerOut={(e) => {
                e.target.style.cursor = "";
              }}
              onClick={() => choose(nodes[i].id)}
              position={p}
              rotation={[0.38, -0.42, 0]}
            >
              <mesh>
                <cylinderGeometry args={[0.53, 0.45, 0.13, 32]} />
                <meshStandardMaterial
                  emissive={active ? "#16e7bc" : "#342281"}
                  emissiveIntensity={active ? 1.5 : 0.5}
                  color={active ? "#49efbf" : "#847aff"}
                />
              </mesh>
              {[0.45, 0.82, 0.56].map((h, j) => (
                <mesh key={j} position={[(j - 1) * 0.23, h / 2, 0.02]}>
                  <boxGeometry args={[0.18, h, 0.21]} />
                  <meshStandardMaterial
                    color={active ? "#93ffed" : "#c3caff"}
                  />
                </mesh>
              ))}
            </group>
          </group>
        );
      })}
    </>
  );
}
export default function HeroScene3D(props) {
  const root = useRef();
  const [visible, set] = useState(true);
  useEffect(() => {
    const observer = new IntersectionObserver(([entry]) =>
      set(entry.isIntersecting),
    );
    observer.observe(root.current);
    return () => observer.disconnect();
  }, []);
  return (
    <div ref={root} className="studio">
      <Canvas
        gl={{
          antialias: true,
          toneMapping: AgXToneMapping,
          toneMappingExposure: 1.08,
        }}
        camera={{ position: [0, 0, 19.86], fov: 35 }}
        dpr={[1, 2]}
        frameloop={visible ? "always" : "demand"}
        onCreated={({ gl }) => {
          gl.toneMapping = AgXToneMapping;
          gl.toneMappingExposure = 1.08;
        }}
      >
        <Network {...props} />
      </Canvas>
    </div>
  );
}
