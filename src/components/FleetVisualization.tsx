import { useRef, useMemo } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls, Grid, Box, Sphere, Text } from '@react-three/drei';
import * as THREE from 'three';
import type { Fleet } from '../types';

interface FleetVisualizationProps {
  fleets: Fleet[];
}

function FleetRobot({ fleet }: { fleet: Fleet }) {
  const meshRef = useRef<THREE.Mesh>(null);

  const color = useMemo(() => {
    switch (fleet.status) {
      case 'active': return '#10b981'; // green
      case 'idle': return '#6b7280'; // gray
      case 'charging': return '#f59e0b'; // amber
      case 'maintenance': return '#ef4444'; // red
      default: return '#6b7280';
    }
  }, [fleet.status]);

  useFrame(() => {
    if (meshRef.current && fleet.status === 'active') {
      meshRef.current.rotation.y += 0.01;
    }
  });

  return (
    <group position={[fleet.position.x, fleet.position.y, fleet.position.z]}>
      <Box ref={meshRef} args={[1, 1.5, 0.8]}>
        <meshStandardMaterial color={color} />
      </Box>
      <Sphere args={[0.3]} position={[0, 1, 0]}>
        <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.5} />
      </Sphere>
      <Text
        position={[0, 2, 0]}
        fontSize={0.3}
        color="white"
        anchorX="center"
        anchorY="middle"
      >
        {fleet.name}
      </Text>
    </group>
  );
}

export function FleetVisualization({ fleets }: FleetVisualizationProps) {
  return (
    <div className="w-full h-full bg-gray-100 dark:bg-gray-950 rounded-xl overflow-hidden">
      <Canvas camera={{ position: [15, 15, 15], fov: 50 }}>
        <ambientLight intensity={0.5} />
        <directionalLight position={[10, 10, 5]} intensity={1} />
        <pointLight position={[-10, 10, -5]} intensity={0.5} />

        <Grid
          args={[30, 30]}
          cellSize={1}
          cellThickness={0.5}
          cellColor="#6b7280"
          sectionSize={5}
          sectionThickness={1}
          sectionColor="#3b82f6"
          fadeDistance={30}
          fadeStrength={1}
          followCamera={false}
          infiniteGrid
        />

        {fleets.map((fleet) => (
          <FleetRobot key={fleet.id} fleet={fleet} />
        ))}

        <OrbitControls
          enablePan={true}
          enableZoom={true}
          enableRotate={true}
          minDistance={5}
          maxDistance={50}
        />
      </Canvas>
    </div>
  );
}
