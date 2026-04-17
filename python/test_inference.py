#!/usr/bin/env python3
"""
Test script to verify inference pipeline works with trained weights
"""
import sys
import torch
import numpy as np
from models.unet_transformer import UNetTransformer
from data.sensor_simulator import SensorSimulator, ManipulationPhase

def test_inference():
    print("=" * 80)
    print("TESTING INFERENCE PIPELINE")
    print("=" * 80)

    # 1. Load model
    print("\n[1/4] Loading model...")
    device = torch.device('cpu')
    model = UNetTransformer(
        input_dim=276,
        hidden_dim=32,  # Match training config
        ff_dim=64,
        output_dim=11,
        num_heads=2,
        dropout=0.1
    )

    # Try loading weights
    weight_path = './weights/model_best.pt'
    try:
        checkpoint = torch.load(weight_path, map_location=device)
        if 'model_state_dict' in checkpoint:
            model.load_state_dict(checkpoint['model_state_dict'])
            print(f"✓ Loaded checkpoint from epoch {checkpoint.get('epoch', 'unknown')}")
            print(f"✓ Training metrics - Val Loss: {checkpoint.get('val_loss', 'N/A'):.4f}, Val Acc: {checkpoint.get('val_accuracy', 'N/A'):.4f}")
        else:
            model.load_state_dict(checkpoint)
            print("✓ Loaded model weights")
    except Exception as e:
        print(f"✗ Error loading weights: {e}")
        return False

    model.eval()
    print(f"✓ Model loaded with {model.count_parameters():,} parameters")

    # 2. Generate test data
    print("\n[2/4] Generating test sensor data...")
    simulator = SensorSimulator(seed=999)
    input_data, labels = simulator.generate_sample(phase=ManipulationPhase.GRASP)
    print(f"✓ Input shape: {input_data.shape}")
    print(f"✓ Ground truth - Grasp success: {labels['grasp_success'].item():.2f}")

    # 3. Run inference
    print("\n[3/4] Running inference...")
    with torch.no_grad():
        output = model(input_data.unsqueeze(0))

    print(f"✓ Output shape: {output.shape}")

    # 4. Parse predictions
    print("\n[4/4] Parsing predictions...")
    pred_grasp = torch.sigmoid(output[0, 0]).item()
    pred_force = output[0, 1:4].numpy()
    pred_nullspace = output[0, 4:11].numpy()

    print(f"✓ Predicted grasp success: {pred_grasp:.4f}")
    print(f"✓ Predicted contact force: [{pred_force[0]:.4f}, {pred_force[1]:.4f}, {pred_force[2]:.4f}] N")
    print(f"✓ Predicted nullspace velocity: [{pred_nullspace[0]:.4f}, ..., {pred_nullspace[-1]:.4f}] rad/s")

    # Compare with ground truth
    gt_grasp = labels['grasp_success'].item()
    gt_force = labels['contact_force'].numpy()

    print("\n" + "=" * 80)
    print("COMPARISON WITH GROUND TRUTH")
    print("=" * 80)
    print(f"Grasp success - Predicted: {pred_grasp:.4f} | Ground truth: {gt_grasp:.4f} | Error: {abs(pred_grasp - gt_grasp):.4f}")
    print(f"Contact force - Predicted: [{pred_force[0]:.2f}, {pred_force[1]:.2f}, {pred_force[2]:.2f}]")
    print(f"Contact force - Ground truth: [{gt_force[0]:.2f}, {gt_force[1]:.2f}, {gt_force[2]:.2f}]")
    print(f"Force error (L2): {np.linalg.norm(pred_force - gt_force):.4f} N")

    print("\n" + "=" * 80)
    print("✓ INFERENCE PIPELINE TEST PASSED")
    print("=" * 80)

    return True

if __name__ == '__main__':
    success = test_inference()
    sys.exit(0 if success else 1)
