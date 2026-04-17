"""
Training script for U-Net Transformer behavior prediction model

Implements:
- Synthetic data generation from SensorSimulator
- Multi-task learning with weighted loss (classification + regression)
- AdamW optimizer with cosine annealing
- Training metrics tracking and checkpointing
- Validation and early stopping
"""

import os
import sys
import argparse
import json
import logging
from datetime import datetime
from pathlib import Path

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
from torch.optim.lr_scheduler import CosineAnnealingLR
import numpy as np
from tqdm import tqdm

from models.unet_transformer import UNetTransformer
from data.sensor_simulator import SensorSimulator, ManipulationPhase

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class SensorDataset(Dataset):
    """PyTorch dataset for sensor data"""

    def __init__(self, simulator, num_samples=10000, phase_distribution=None):
        """
        Args:
            simulator: SensorSimulator instance
            num_samples: Number of samples to generate
            phase_distribution: Optional dict mapping phase to probability
        """
        self.simulator = simulator
        self.num_samples = num_samples

        # Default: balanced across phases
        if phase_distribution is None:
            phase_distribution = {
                ManipulationPhase.IDLE: 0.1,
                ManipulationPhase.APPROACH: 0.2,
                ManipulationPhase.GRASP: 0.3,
                ManipulationPhase.INSERT: 0.3,
                ManipulationPhase.RELEASE: 0.1
            }

        self.phase_distribution = phase_distribution

    def __len__(self):
        return self.num_samples

    def __getitem__(self, idx):
        # Sample phase according to distribution
        phases = list(self.phase_distribution.keys())
        probs = list(self.phase_distribution.values())
        phase = np.random.choice(phases, p=probs)

        # Generate sample
        input_data, labels = self.simulator.generate_sample(phase=phase)

        # Concatenate labels into single tensor for easier handling
        label_vector = torch.cat([
            labels['grasp_success'],        # (1,)
            labels['contact_force'],        # (3,)
            labels['nullspace_velocity']    # (7,)
        ])  # Total: (11,)

        return input_data, label_vector


class MultiTaskLoss(nn.Module):
    """
    Multi-task loss combining classification and regression

    - Grasp success: Binary cross-entropy
    - Contact force: MSE loss
    - Nullspace velocity: MSE loss
    """

    def __init__(self, weights=None):
        super().__init__()

        # Default weights
        if weights is None:
            weights = {
                'grasp': 2.0,      # Classification is more important
                'force': 1.0,       # Contact force prediction
                'nullspace': 0.5    # Nullspace is secondary
            }

        self.weights = weights
        self.bce = nn.BCEWithLogitsLoss()
        self.mse = nn.MSELoss()

    def forward(self, predictions, targets):
        """
        Args:
            predictions: (batch, 11) model output
            targets: (batch, 11) ground truth

        Returns:
            total_loss: weighted sum
            loss_dict: individual losses for logging
        """
        batch_size = predictions.shape[0]

        # Parse predictions and targets
        pred_grasp = predictions[:, 0]          # (batch,)
        pred_force = predictions[:, 1:4]        # (batch, 3)
        pred_nullspace = predictions[:, 4:11]   # (batch, 7)

        target_grasp = targets[:, 0]
        target_force = targets[:, 1:4]
        target_nullspace = targets[:, 4:11]

        # Compute individual losses
        loss_grasp = self.bce(pred_grasp, target_grasp)
        loss_force = self.mse(pred_force, target_force)
        loss_nullspace = self.mse(pred_nullspace, target_nullspace)

        # Weighted combination
        total_loss = (
            self.weights['grasp'] * loss_grasp +
            self.weights['force'] * loss_force +
            self.weights['nullspace'] * loss_nullspace
        )

        loss_dict = {
            'total': total_loss.item(),
            'grasp': loss_grasp.item(),
            'force': loss_force.item(),
            'nullspace': loss_nullspace.item()
        }

        return total_loss, loss_dict


def train_epoch(model, dataloader, criterion, optimizer, device):
    """Train for one epoch"""
    model.train()

    total_loss = 0
    loss_components = {'grasp': 0, 'force': 0, 'nullspace': 0}

    pbar = tqdm(dataloader, desc='Training')
    for inputs, targets in pbar:
        inputs = inputs.to(device)
        targets = targets.to(device)

        # Forward pass
        optimizer.zero_grad()
        outputs = model(inputs)

        # Compute loss
        loss, loss_dict = criterion(outputs, targets)

        # Backward pass
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        optimizer.step()

        # Accumulate metrics
        total_loss += loss_dict['total']
        for key in loss_components:
            loss_components[key] += loss_dict[key]

        # Update progress bar
        pbar.set_postfix({'loss': f"{loss_dict['total']:.4f}"})

    # Average over batches
    num_batches = len(dataloader)
    avg_loss = total_loss / num_batches
    avg_components = {k: v / num_batches for k, v in loss_components.items()}

    return avg_loss, avg_components


def validate(model, dataloader, criterion, device):
    """Validate the model"""
    model.eval()

    total_loss = 0
    loss_components = {'grasp': 0, 'force': 0, 'nullspace': 0}

    # Compute accuracy for grasp classification
    correct = 0
    total = 0

    with torch.no_grad():
        for inputs, targets in dataloader:
            inputs = inputs.to(device)
            targets = targets.to(device)

            outputs = model(inputs)
            loss, loss_dict = criterion(outputs, targets)

            total_loss += loss_dict['total']
            for key in loss_components:
                loss_components[key] += loss_dict[key]

            # Accuracy for grasp success
            pred_grasp = torch.sigmoid(outputs[:, 0]) > 0.5
            target_grasp = targets[:, 0] > 0.5
            correct += (pred_grasp == target_grasp).sum().item()
            total += targets.shape[0]

    num_batches = len(dataloader)
    avg_loss = total_loss / num_batches
    avg_components = {k: v / num_batches for k, v in loss_components.items()}
    accuracy = correct / total

    return avg_loss, avg_components, accuracy


def train(args):
    """Main training loop"""

    try:
        # Setup
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        logger.info(f"Using device: {device}")

        if torch.cuda.is_available():
            logger.info(f"GPU: {torch.cuda.get_device_name(0)}")
            logger.info(f"GPU Memory: {torch.cuda.get_device_properties(0).total_memory / 1e9:.2f} GB")

        # Create output directory
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_dir = Path(args.output_dir) / f"run_{timestamp}"
        output_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Output directory: {output_dir}")

        # Save config
        config = vars(args)
        config['device'] = str(device)
        with open(output_dir / 'config.json', 'w') as f:
            json.dump(config, f, indent=2)
        logger.info("Configuration saved")

        # Create datasets
        logger.info("Generating training data...")
        train_simulator = SensorSimulator(seed=args.seed)
        train_dataset = SensorDataset(train_simulator, num_samples=args.train_samples)

        val_simulator = SensorSimulator(seed=args.seed + 1)
        val_dataset = SensorDataset(val_simulator, num_samples=args.val_samples)
        logger.info(f"Training samples: {len(train_dataset)}, Validation samples: {len(val_dataset)}")

        train_loader = DataLoader(
            train_dataset,
            batch_size=args.batch_size,
            shuffle=True,
            num_workers=args.num_workers,
            pin_memory=True if device.type == 'cuda' else False
        )

        val_loader = DataLoader(
            val_dataset,
            batch_size=args.batch_size,
            shuffle=False,
            num_workers=args.num_workers,
            pin_memory=True if device.type == 'cuda' else False
        )

        # Create model
        logger.info("Creating model...")
        model = UNetTransformer(
            input_dim=276,
            hidden_dim=args.hidden_dim,
            ff_dim=args.ff_dim,
            output_dim=11,
            num_heads=args.num_heads,
            dropout=args.dropout
        )
        model = model.to(device)
        logger.info(f"Model parameters: {model.count_parameters():,}")

        # Loss and optimizer
        criterion = MultiTaskLoss(weights={
            'grasp': args.grasp_weight,
            'force': args.force_weight,
            'nullspace': args.nullspace_weight
        })
        logger.info(f"Loss weights: grasp={args.grasp_weight}, force={args.force_weight}, nullspace={args.nullspace_weight}")

        optimizer = optim.AdamW(
            model.parameters(),
            lr=args.lr,
            weight_decay=args.weight_decay
        )

        scheduler = CosineAnnealingLR(
            optimizer,
            T_max=args.epochs,
            eta_min=args.lr * 0.01
        )

        # Training loop
        logger.info(f"\nTraining for {args.epochs} epochs...")
        logger.info(f"Batch size: {args.batch_size}, Learning rate: {args.lr}")
        best_val_loss = float('inf')
        patience_counter = 0

        history = {
            'train_loss': [],
            'val_loss': [],
            'val_accuracy': [],
            'learning_rate': []
        }

        for epoch in range(args.epochs):
            print(f"\nEpoch {epoch + 1}/{args.epochs}")

            # Train
            train_loss, train_components = train_epoch(
                model, train_loader, criterion, optimizer, device
            )

            # Validate
            val_loss, val_components, val_accuracy = validate(
                model, val_loader, criterion, device
            )

            # Update learning rate
            scheduler.step()
            current_lr = scheduler.get_last_lr()[0]

            # Log metrics
            print(f"Train Loss: {train_loss:.4f} | Val Loss: {val_loss:.4f} | Val Acc: {val_accuracy:.4f}")
            print(f"  Grasp: {val_components['grasp']:.4f} | Force: {val_components['force']:.4f} | Nullspace: {val_components['nullspace']:.4f}")
            print(f"  LR: {current_lr:.6f}")

            history['train_loss'].append(train_loss)
            history['val_loss'].append(val_loss)
            history['val_accuracy'].append(val_accuracy)
            history['learning_rate'].append(current_lr)

            # Save checkpoint
            checkpoint = {
                'epoch': epoch + 1,
                'model_state_dict': model.state_dict(),
                'optimizer_state_dict': optimizer.state_dict(),
                'scheduler_state_dict': scheduler.state_dict(),
                'train_loss': train_loss,
                'val_loss': val_loss,
                'val_accuracy': val_accuracy
            }

            torch.save(checkpoint, output_dir / 'latest.pt')

            # Save best model
            if val_loss < best_val_loss:
                best_val_loss = val_loss
                torch.save(checkpoint, output_dir / 'best.pt')
                print(f"  ✓ New best model (val_loss: {val_loss:.4f})")
                patience_counter = 0
            else:
                patience_counter += 1

            # Early stopping
            if patience_counter >= args.patience:
                print(f"\nEarly stopping triggered after {epoch + 1} epochs")
                break

            # Save training history
            with open(output_dir / 'history.json', 'w') as f:
                json.dump(history, f, indent=2)

        # Save final model weights only (for deployment)
        weights_path = output_dir / 'model_weights.pt'
        torch.save(model.state_dict(), weights_path)
        logger.info(f"Model weights saved to {weights_path}")

        logger.info(f"\nTraining complete! Models saved to {output_dir}")
        logger.info(f"Best validation loss: {best_val_loss:.4f}")

        return model, history

    except KeyboardInterrupt:
        logger.warning("\nTraining interrupted by user")
        raise
    except Exception as e:
        logger.error(f"Training failed with error: {e}", exc_info=True)
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Train U-Net Transformer')

    # Data
    parser.add_argument('--train-samples', type=int, default=10000,
                       help='Number of training samples')
    parser.add_argument('--val-samples', type=int, default=2000,
                       help='Number of validation samples')
    parser.add_argument('--batch-size', type=int, default=64,
                       help='Batch size')
    parser.add_argument('--num-workers', type=int, default=4,
                       help='Number of data loading workers')

    # Model
    parser.add_argument('--hidden-dim', type=int, default=128,
                       help='Hidden dimension')
    parser.add_argument('--ff-dim', type=int, default=256,
                       help='Feedforward dimension')
    parser.add_argument('--num-heads', type=int, default=4,
                       help='Number of attention heads')
    parser.add_argument('--dropout', type=float, default=0.1,
                       help='Dropout rate')

    # Training
    parser.add_argument('--epochs', type=int, default=50,
                       help='Number of epochs')
    parser.add_argument('--lr', type=float, default=1e-3,
                       help='Learning rate')
    parser.add_argument('--weight-decay', type=float, default=1e-4,
                       help='Weight decay')
    parser.add_argument('--patience', type=int, default=10,
                       help='Early stopping patience')

    # Loss weights
    parser.add_argument('--grasp-weight', type=float, default=2.0,
                       help='Weight for grasp loss')
    parser.add_argument('--force-weight', type=float, default=1.0,
                       help='Weight for force loss')
    parser.add_argument('--nullspace-weight', type=float, default=0.5,
                       help='Weight for nullspace loss')

    # Misc
    parser.add_argument('--output-dir', type=str, default='./outputs',
                       help='Output directory')
    parser.add_argument('--seed', type=int, default=42,
                       help='Random seed')

    args = parser.parse_args()

    # Set seeds
    torch.manual_seed(args.seed)
    np.random.seed(args.seed)

    # Train
    train(args)
