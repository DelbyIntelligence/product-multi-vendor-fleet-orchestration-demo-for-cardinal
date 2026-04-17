"""
Realistic sensor data simulator for training the behavior prediction model

Simulates:
- 16x16 pressure sensor grid on smart glove
- 6-axis IMU (accelerometer + gyroscope)
- 7-DOF robot joint state (angles + velocities)
- Ground truth labels (grasp success, contact forces, optimal nullspace)
"""

import numpy as np
import torch
from typing import Dict, Tuple
from dataclasses import dataclass


@dataclass
class RobotConfig:
    """7-DOF robot arm configuration"""
    num_joints: int = 7
    joint_limits: Tuple[float, float] = (-3.14, 3.14)
    velocity_limits: Tuple[float, float] = (-2.0, 2.0)


@dataclass
class GloveConfig:
    """Smart glove sensor configuration"""
    pressure_grid_size: int = 16
    max_pressure: float = 100.0  # N/cm²
    imu_accel_range: float = 16.0  # m/s²
    imu_gyro_range: float = 8.0  # rad/s


class ManipulationPhase:
    """Task phases for cable insertion"""
    IDLE = 0
    APPROACH = 1
    GRASP = 2
    INSERT = 3
    RELEASE = 4


class SensorSimulator:
    """Generate realistic sensor data for various manipulation scenarios"""

    def __init__(self, robot_config=None, glove_config=None, seed=None):
        self.robot_cfg = robot_config or RobotConfig()
        self.glove_cfg = glove_config or GloveConfig()

        if seed is not None:
            np.random.seed(seed)
            torch.manual_seed(seed)

    def generate_pressure_pattern(
        self,
        phase: int,
        grasp_quality: float = 0.8,
        noise_level: float = 0.05
    ) -> np.ndarray:
        """
        Generate realistic 16x16 pressure distribution

        Args:
            phase: Manipulation phase (0-4)
            grasp_quality: Quality factor [0, 1] - higher means better contact
            noise_level: Sensor noise standard deviation

        Returns:
            (16, 16) pressure grid in N/cm²
        """
        grid = np.zeros((16, 16))

        if phase == ManipulationPhase.IDLE or phase == ManipulationPhase.APPROACH:
            # No contact
            noise = np.random.randn(16, 16) * noise_level * 2
            return np.maximum(0, noise)

        elif phase == ManipulationPhase.GRASP or phase == ManipulationPhase.INSERT:
            # Simulate finger contact regions
            # Thumb: bottom-left
            # Index: top-right
            # Middle: top-center
            # Ring: center-right
            # Pinky: bottom-right

            finger_centers = [
                (3, 3),   # Thumb
                (12, 12), # Index
                (12, 8),  # Middle
                (8, 13),  # Ring
                (4, 13)   # Pinky
            ]

            finger_forces = [0.3, 0.35, 0.25, 0.1, 0.05]  # Relative force distribution

            for (cy, cx), force_ratio in zip(finger_centers, finger_forces):
                # Gaussian pressure distribution
                y, x = np.ogrid[0:16, 0:16]
                radius = 2.5 * grasp_quality  # Better grasp = tighter contact
                distance = np.sqrt((x - cx)**2 + (y - cy)**2)
                contact = np.exp(-distance**2 / (2 * radius**2))

                # Scale by grasp quality and finger force
                pressure = contact * force_ratio * self.glove_cfg.max_pressure * grasp_quality
                grid += pressure

            # Add dynamic variation during insertion
            if phase == ManipulationPhase.INSERT:
                # Oscillating pressure during insertion motion
                time_factor = np.random.uniform(0, 2 * np.pi)
                modulation = 1.0 + 0.2 * np.sin(time_factor)
                grid *= modulation

        elif phase == ManipulationPhase.RELEASE:
            # Decaying contact
            decay_factor = np.random.uniform(0.2, 0.5)
            grid = self.generate_pressure_pattern(ManipulationPhase.GRASP, grasp_quality, noise_level)
            grid *= decay_factor

        # Add sensor noise
        noise = np.random.randn(16, 16) * noise_level * self.glove_cfg.max_pressure
        grid += noise
        grid = np.maximum(0, grid)  # Pressure cannot be negative

        return grid

    def generate_imu_data(
        self,
        phase: int,
        velocity: np.ndarray,
        angular_velocity: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Generate IMU readings (accelerometer + gyroscope)

        Args:
            phase: Manipulation phase
            velocity: Current end-effector velocity (3D)
            angular_velocity: Current angular velocity (3D)

        Returns:
            accel (3,): Accelerometer reading in m/s²
            gyro (3,): Gyroscope reading in rad/s
        """
        # Accelerometer: derivative of velocity + gravity + noise
        accel = np.random.randn(3) * 0.1  # Process noise

        if phase == ManipulationPhase.APPROACH:
            accel += np.array([0, 0, -9.81])  # Gravity (moving down)
            accel += velocity * 2.0  # Motion acceleration

        elif phase == ManipulationPhase.GRASP:
            accel += np.array([0, 0, -9.81])
            # Impact spike during grasp
            impact = np.random.uniform(0, 5.0)
            accel += np.random.randn(3) * impact

        elif phase == ManipulationPhase.INSERT:
            accel += np.array([0, 0, -9.81])
            accel += velocity * 3.0  # Insertion motion

        # Gyroscope: angular velocity + bias + noise
        gyro = angular_velocity.copy()
        gyro += np.random.randn(3) * 0.01  # Sensor noise
        gyro += np.random.randn(3) * 0.02  # Bias drift

        # Clamp to sensor ranges
        accel = np.clip(accel, -self.glove_cfg.imu_accel_range, self.glove_cfg.imu_accel_range)
        gyro = np.clip(gyro, -self.glove_cfg.imu_gyro_range, self.glove_cfg.imu_gyro_range)

        return accel, gyro

    def generate_joint_state(
        self,
        phase: int,
        skill_level: float = 0.8
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Generate robot joint state (angles + velocities)

        Args:
            phase: Manipulation phase
            skill_level: Operator skill [0, 1] - higher is smoother

        Returns:
            joint_angles (7,): Joint angles in radians
            joint_velocities (7,): Joint velocities in rad/s
        """
        # Base configuration for each phase
        phase_configs = {
            ManipulationPhase.IDLE: np.array([0, -0.5, 0, -1.5, 0, 1.0, 0.8]),
            ManipulationPhase.APPROACH: np.array([0.3, -0.7, 0.2, -1.8, 0.1, 1.2, 0.9]),
            ManipulationPhase.GRASP: np.array([0.5, -1.0, 0.3, -2.0, 0.2, 1.5, 1.0]),
            ManipulationPhase.INSERT: np.array([0.6, -1.2, 0.4, -2.1, 0.3, 1.6, 1.1]),
            ManipulationPhase.RELEASE: np.array([0.4, -0.9, 0.2, -1.9, 0.1, 1.4, 0.95])
        }

        # Get base configuration with skill-dependent noise
        base_angles = phase_configs.get(phase, phase_configs[ManipulationPhase.IDLE])
        noise_scale = 0.1 * (1.0 - skill_level)  # Better skill = less noise
        joint_angles = base_angles + np.random.randn(7) * noise_scale

        # Velocities depend on phase
        if phase == ManipulationPhase.IDLE:
            joint_velocities = np.random.randn(7) * 0.02
        elif phase == ManipulationPhase.APPROACH:
            joint_velocities = np.random.randn(7) * 0.2 + 0.1
        elif phase == ManipulationPhase.INSERT:
            joint_velocities = np.random.randn(7) * 0.15 + 0.05
        else:
            joint_velocities = np.random.randn(7) * 0.1

        # Smooth velocities for skilled operators
        joint_velocities *= (0.5 + 0.5 * skill_level)

        # Clamp to limits
        joint_angles = np.clip(joint_angles, *self.robot_cfg.joint_limits)
        joint_velocities = np.clip(joint_velocities, *self.robot_cfg.velocity_limits)

        return joint_angles, joint_velocities

    def compute_ground_truth(
        self,
        pressure: np.ndarray,
        phase: int,
        skill_level: float
    ) -> Dict[str, np.ndarray]:
        """
        Compute ground truth labels

        Args:
            pressure: (16, 16) pressure grid
            phase: Manipulation phase
            skill_level: Operator skill level

        Returns:
            dict with 'grasp_success', 'contact_force', 'nullspace_velocity'
        """
        # Grasp success probability
        if phase < ManipulationPhase.GRASP:
            grasp_success = 0.0
        else:
            # Success based on pressure distribution quality
            total_pressure = np.sum(pressure)
            pressure_balance = 1.0 - np.std(pressure[pressure > 5]) / (np.mean(pressure[pressure > 5]) + 1e-6)
            grasp_success = (0.3 * total_pressure / 100.0 +
                           0.4 * pressure_balance +
                           0.3 * skill_level)
            grasp_success = np.clip(grasp_success, 0, 1)

        # Contact force (sum of pressures converted to Newtons)
        total_force = np.sum(pressure) * 0.01  # cm² to m² conversion
        # Distribute force in 3D based on grasp geometry
        contact_force = np.array([
            total_force * 0.3 * np.random.uniform(0.8, 1.2),  # x
            total_force * 0.2 * np.random.uniform(0.8, 1.2),  # y
            total_force * 0.5 * np.random.uniform(0.8, 1.2)   # z (dominant)
        ])

        # Optimal nullspace velocity (7-DOF)
        # Balances comfort, energy harvesting, and singularity avoidance
        nullspace_velocity = np.zeros(7)

        if phase >= ManipulationPhase.GRASP:
            # Compute from pressure asymmetry
            left_pressure = np.sum(pressure[:, :8])
            right_pressure = np.sum(pressure[:, 8:])
            asymmetry = (right_pressure - left_pressure) / (left_pressure + right_pressure + 1e-6)

            # Nullspace motion to balance contact
            nullspace_velocity[0] = -asymmetry * 0.5  # Shoulder
            nullspace_velocity[2] = asymmetry * 0.3   # Elbow
            nullspace_velocity[4] = -asymmetry * 0.2  # Wrist

            # Add energy harvesting optimization (prefer medium velocities)
            optimal_energy_vel = 2.0  # rad/s
            nullspace_velocity[1] = np.random.uniform(1.5, 2.5)  # Shoulder rotation
            nullspace_velocity[3] = np.random.uniform(-2.5, -1.5)  # Wrist rotation

        return {
            'grasp_success': np.array([grasp_success], dtype=np.float32),
            'contact_force': contact_force.astype(np.float32),
            'nullspace_velocity': nullspace_velocity.astype(np.float32)
        }

    def generate_sample(
        self,
        phase: int = None,
        skill_level: float = None
    ) -> Tuple[torch.Tensor, Dict[str, torch.Tensor]]:
        """
        Generate a single training sample

        Args:
            phase: Manipulation phase (random if None)
            skill_level: Operator skill (random if None)

        Returns:
            input_tensor: (276,) sensor data
            labels: dict with ground truth
        """
        if phase is None:
            phase = np.random.randint(0, 5)
        if skill_level is None:
            skill_level = np.random.beta(2, 2)  # Beta distribution for realistic skill spread

        # Generate sensor data
        grasp_quality = 0.3 + 0.7 * skill_level  # Better skill = better grasp
        pressure = self.generate_pressure_pattern(phase, grasp_quality)

        velocity = np.random.randn(3) * 0.1
        angular_velocity = np.random.randn(3) * 0.2
        accel, gyro = self.generate_imu_data(phase, velocity, angular_velocity)

        joint_angles, joint_velocities = self.generate_joint_state(phase, skill_level)

        # Flatten and concatenate input
        input_vector = np.concatenate([
            pressure.flatten(),  # (256,)
            accel,               # (3,)
            gyro,                # (3,)
            joint_angles,        # (7,)
            joint_velocities     # (7,)
        ])  # Total: 276

        # Compute ground truth
        labels = self.compute_ground_truth(pressure, phase, skill_level)

        # Convert to tensors
        input_tensor = torch.from_numpy(input_vector).float()
        label_tensors = {
            k: torch.from_numpy(v).float() for k, v in labels.items()
        }

        return input_tensor, label_tensors


if __name__ == '__main__':
    # Test simulator
    simulator = SensorSimulator(seed=42)

    print("Generating test samples...")
    for phase in range(5):
        phase_name = ['IDLE', 'APPROACH', 'GRASP', 'INSERT', 'RELEASE'][phase]
        input_data, labels = simulator.generate_sample(phase=phase, skill_level=0.8)

        print(f"\n{phase_name}:")
        print(f"  Input shape: {input_data.shape}")
        print(f"  Grasp success: {labels['grasp_success'].item():.3f}")
        print(f"  Contact force: {labels['contact_force'].numpy()}")
        print(f"  Nullspace velocity norm: {torch.norm(labels['nullspace_velocity']).item():.3f}")
