# Training Pipeline Guide

Complete guide for training the U-Net Transformer behavior prediction model.

## Quick Start

### CPU Training (Testing/Development)
```bash
# Small config (5 epochs, 500 samples, ~12 seconds)
python3 train_small.py

# Verify weights
python3 test_inference.py
```

### GPU Training (Production)
```bash
# On GPU instance (AWS g5.2xlarge recommended)
./launch_gpu_training.sh medium

# Or for production model:
./launch_gpu_training.sh full
```

---

## Training Configurations

### Small Config (CPU-friendly)
- **Use case:** Testing pipeline, CI/CD, quick experiments
- **Training samples:** 500
- **Validation samples:** 100
- **Batch size:** 8
- **Epochs:** 5
- **Model:** hidden_dim=32, ff_dim=64, num_heads=2
- **Parameters:** ~20k
- **Training time:** ~12 seconds on CPU
- **Memory:** < 500MB
- **Expected performance:** Val loss ~0.9, Val acc 100%

### Medium Config (GPU)
- **Use case:** Standard production training
- **Training samples:** 10,000
- **Validation samples:** 2,000
- **Batch size:** 128
- **Epochs:** 20
- **Model:** hidden_dim=128, ff_dim=256, num_heads=4
- **Parameters:** ~1.2M
- **Training time:** ~30 minutes on g5.2xlarge
- **Memory:** ~4GB GPU
- **Expected performance:** Val loss ~0.3, Val acc >99%

### Full Config (GPU)
- **Use case:** Best performance, research
- **Training samples:** 50,000
- **Validation samples:** 10,000
- **Batch size:** 256
- **Epochs:** 50
- **Model:** hidden_dim=256, ff_dim=512, num_heads=8
- **Parameters:** ~4.5M
- **Training time:** ~2 hours on g5.2xlarge
- **Memory:** ~12GB GPU
- **Expected performance:** Val loss ~0.15, Val acc >99.5%

---

## Manual Training

### Basic Usage
```bash
python3 train.py \
  --train-samples 10000 \
  --val-samples 2000 \
  --batch-size 64 \
  --epochs 20 \
  --hidden-dim 128 \
  --output-dir ./weights
```

### All Arguments
```bash
python3 train.py \
  # Data
  --train-samples 10000 \
  --val-samples 2000 \
  --batch-size 64 \
  --num-workers 4 \
  \
  # Model architecture
  --hidden-dim 128 \
  --ff-dim 256 \
  --num-heads 4 \
  --dropout 0.1 \
  \
  # Training
  --epochs 50 \
  --lr 1e-3 \
  --weight-decay 1e-4 \
  --patience 10 \
  \
  # Loss weights
  --grasp-weight 2.0 \
  --force-weight 1.0 \
  --nullspace-weight 0.5 \
  \
  # Output
  --output-dir ./weights \
  --seed 42
```

---

## GPU Instance Setup

### AWS EC2 Recommendations

| Instance Type | GPU | vCPUs | RAM | Price/hr | Best For |
|---------------|-----|-------|-----|----------|----------|
| g5.2xlarge | 1x A10G (24GB) | 8 | 32GB | $1.21 | **Recommended** - Medium/Full config |
| g5.4xlarge | 1x A10G (24GB) | 16 | 64GB | $1.63 | Fastest single-GPU |
| p3.2xlarge | 1x V100 (16GB) | 8 | 61GB | $3.06 | Legacy, expensive |

### Setup Script
```bash
# 1. Launch g5.2xlarge with Ubuntu 20.04 + CUDA 11.8
# 2. SSH into instance
ssh -i key.pem ubuntu@<instance-ip>

# 3. Install dependencies
sudo apt update
sudo apt install -y python3-pip git
pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
pip3 install fastapi uvicorn pydantic numpy tqdm

# 4. Clone repo
git clone <repo-url>
cd python

# 5. Run training
./launch_gpu_training.sh medium
```

---

## Output Files

Training produces several files in `weights/run_<timestamp>/`:

### Checkpoint Files
- **best.pt** (256KB-50MB): Best model checkpoint
  - Contains: model, optimizer, scheduler state
  - Use for: resuming training, deployment
  
- **latest.pt**: Latest epoch checkpoint
  - Same format as best.pt
  - Use for: crash recovery

- **model_weights.pt** (86KB-20MB): Weights-only
  - Smaller file for deployment
  - Use for: inference-only servers

### Metadata Files
- **config.json**: Full training configuration
- **history.json**: Training/validation metrics per epoch
  - Plot with: `python3 visualize_training.py --history history.json`

---

## Monitoring Training

### Real-time Progress
Training prints:
```
Epoch 1/50
Training: 100%|██████████| 157/157 [00:15<00:00, 10.47it/s, loss=2.3456]
Train Loss: 2.3456 | Val Loss: 1.8234 | Val Acc: 0.9800
  Grasp: 0.0823 | Force: 1.6234 | Nullspace: 0.1458
  LR: 0.001000
  ✓ New best model (val_loss: 1.8234)
```

### Metrics Explained
- **Train Loss:** Average loss on training set
- **Val Loss:** Average loss on validation set (lower is better)
- **Val Acc:** Grasp success classification accuracy (0-1)
- **Grasp:** Binary classification loss (BCEWithLogitsLoss)
- **Force:** Contact force regression loss (MSE)
- **Nullspace:** Nullspace velocity regression loss (MSE)
- **LR:** Current learning rate (cosine annealing)

### Early Stopping
- Monitors validation loss
- Saves best model automatically
- Stops if no improvement after `--patience` epochs (default 10)

---

## Troubleshooting

### CUDA Out of Memory
```
RuntimeError: CUDA out of memory
```
**Solutions:**
- Reduce `--batch-size` (try 64 → 32 → 16)
- Reduce model size: `--hidden-dim 128 → 64`, `--ff-dim 256 → 128`
- Use gradient accumulation (modify train.py)
- Use mixed precision training (modify train.py)

### Slow Training on CPU
```
Training: 2%|▏| 3/157 [01:30<1:15:20, 29.35s/it]
```
**Solutions:**
- Use `train_small.py` for CPU (fast test config)
- Switch to GPU instance for production training
- Reduce `--num-workers` to 0 on CPU

### Loss Not Decreasing
```
Epoch 5/50
Train Loss: 8.7483 | Val Loss: 8.6234 | Val Acc: 0.5000
```
**Solutions:**
- Check data generation (run `test_inference.py`)
- Increase learning rate: `--lr 1e-2`
- Reduce model size if overfitting
- Increase training samples: `--train-samples 20000`

### NaN Loss
```
Train Loss: nan | Val Loss: nan
```
**Solutions:**
- Reduce learning rate: `--lr 1e-4`
- Check for data issues (run `test_inference.py`)
- Add gradient clipping (already enabled at 1.0)
- Check loss weights are reasonable

---

## Verification

After training, verify the model works:

```bash
# 1. Run inference test
python3 test_inference.py

# Expected output:
# ✓ INFERENCE PIPELINE TEST PASSED
# Grasp prediction error < 0.1
# Force error < 1.0 N

# 2. Start inference server
python3 inference.py --model-path ./weights/model_best.pt

# 3. Test HTTP endpoint
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d @test_data.json
```

---

## Next Steps

After training:
1. ✓ Verify inference works: `python3 test_inference.py`
2. Start API server: `python3 inference.py`
3. Deploy with Docker: `docker build -t fleet-demo .`
4. Set up CI/CD pipeline
5. Monitor production metrics

For questions or issues, see README.md or open an issue.
