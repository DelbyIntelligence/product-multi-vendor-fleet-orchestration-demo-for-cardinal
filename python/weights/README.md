# Model Weights

This directory contains trained model weights for the U-Net Transformer behavior prediction model.

## Available Weights

### model_best.pt (256KB)
- **Full checkpoint** including model, optimizer, and scheduler state
- Training epoch: 5
- Validation loss: 0.9017
- Validation accuracy: 100%
- Model architecture: hidden_dim=32, ff_dim=64, num_heads=2
- Parameters: 19,915
- Use this for resuming training or deployment

### model_weights.pt (86KB)
- **Weights-only** file (state_dict only)
- Smaller size for deployment
- Same trained weights as model_best.pt
- Use this for inference-only deployments

## Training Configuration

**Small CPU-friendly config** (used for these weights):
- Training samples: 500
- Validation samples: 100
- Batch size: 8
- Epochs: 5
- Learning rate: 0.001
- Device: CPU
- Training time: ~12 seconds

## Performance Metrics

| Metric | Value |
|--------|-------|
| Final validation loss | 0.9017 |
| Final validation accuracy | 100% |
| Grasp prediction accuracy | 100% |
| Force prediction MSE | 0.809 |
| Nullspace prediction MSE | 0.076 |

## Usage

### Load for inference:
```python
import torch
from models.unet_transformer import UNetTransformer

model = UNetTransformer(
    input_dim=276,
    hidden_dim=32,
    ff_dim=64,
    output_dim=11,
    num_heads=2,
    dropout=0.1
)

checkpoint = torch.load('weights/model_best.pt', map_location='cpu')
model.load_state_dict(checkpoint['model_state_dict'])
model.eval()
```

### Load weights-only:
```python
model.load_state_dict(torch.load('weights/model_weights.pt', map_location='cpu'))
```

## Training for Production

This is a **SMALL test model** trained on CPU. For production use, train a larger model on GPU:

```bash
# On GPU instance (g5.2xlarge recommended)
./launch_gpu_training.sh medium
```

Expected performance with full training:
- Medium config (10k samples, 20 epochs): Val loss ~0.3, ~30 minutes on GPU
- Full config (50k samples, 50 epochs): Val loss ~0.15, ~2 hours on GPU

## Verification

To verify weights work correctly:
```bash
python3 test_inference.py
```

Expected output: Grasp prediction error < 0.05, Force error < 0.5N

---

Generated: 2026-04-17 (CPU training pipeline test)
