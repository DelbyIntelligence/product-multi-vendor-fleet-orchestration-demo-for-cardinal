#!/usr/bin/env python3
"""
Wrapper script to train with small CPU-friendly config
"""
import json
import sys
from train import train
import argparse
import torch
import numpy as np

# Load small config
with open('train_config_small.json', 'r') as f:
    config = json.load(f)

# Create argparse namespace from config
parser = argparse.ArgumentParser()

# Data args
parser.add_argument('--train-samples', type=int, default=config['data']['train_samples'])
parser.add_argument('--val-samples', type=int, default=config['data']['val_samples'])
parser.add_argument('--batch-size', type=int, default=config['data']['batch_size'])
parser.add_argument('--num-workers', type=int, default=config['data']['num_workers'])

# Model args
parser.add_argument('--hidden-dim', type=int, default=config['model']['hidden_dim'])
parser.add_argument('--ff-dim', type=int, default=config['model']['ff_dim'])
parser.add_argument('--num-heads', type=int, default=config['model']['num_heads'])
parser.add_argument('--dropout', type=float, default=config['model']['dropout'])

# Training args
parser.add_argument('--epochs', type=int, default=config['training']['epochs'])
parser.add_argument('--lr', type=float, default=config['training']['lr'])
parser.add_argument('--weight-decay', type=float, default=config['training']['weight_decay'])
parser.add_argument('--patience', type=int, default=config['training']['patience'])

# Loss weights
parser.add_argument('--grasp-weight', type=float, default=config['loss_weights']['grasp_weight'])
parser.add_argument('--force-weight', type=float, default=config['loss_weights']['force_weight'])
parser.add_argument('--nullspace-weight', type=float, default=config['loss_weights']['nullspace_weight'])

# Misc
parser.add_argument('--output-dir', type=str, default=config['output_dir'])
parser.add_argument('--seed', type=int, default=config['seed'])

args = parser.parse_args()

# Set seeds
torch.manual_seed(args.seed)
np.random.seed(args.seed)

print("=" * 80)
print("TRAINING WITH SMALL CPU-FRIENDLY CONFIG")
print("=" * 80)
print(f"Model size: hidden_dim={args.hidden_dim}, ff_dim={args.ff_dim}, num_heads={args.num_heads}")
print(f"Data: {args.train_samples} train samples, {args.val_samples} val samples")
print(f"Training: {args.epochs} epochs, batch_size={args.batch_size}")
print(f"Output: {args.output_dir}")
print("=" * 80)
print()

# Run training
train(args)
