# Quick Start Guide

Get up and running with the U-Net Transformer behavior prediction model in 5 minutes.

## ⚡ CPU Quick Test (12 seconds)

```bash
# 1. Train tiny model on CPU
python3 train_small.py

# 2. Verify inference works
python3 test_inference.py

# 3. Start API server
python3 inference.py

# 4. Test endpoint (in another terminal)
curl http://localhost:8000/health
```

**Expected output:**
- Training completes in ~12 seconds
- Validation accuracy: 100%
- Inference test passes
- API responds with model status

---

## 🚀 GPU Production Training

### Prerequisites
- AWS g5.2xlarge instance (or equivalent)
- Ubuntu 20.04 + CUDA 11.8+
- PyTorch with CUDA support

### Setup
```bash
# Install PyTorch with CUDA
pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# Install other dependencies
pip3 install -r requirements.txt
```

### Train
```bash
# Medium config (~30 min, production-ready)
./launch_gpu_training.sh medium

# Or full config (~2 hours, best performance)
./launch_gpu_training.sh full
```

### Deploy
```bash
# Update inference.py architecture to match trained model
# Edit line 135-140 to set hidden_dim=128, ff_dim=256, num_heads=4

# Start server
python3 inference.py --model-path weights/model_best.pt

# Test
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{
    "pressure": [[0.0, ...], ...],  # 16x16 grid
    "accel": [0.0, 0.0, -9.81],
    "gyro": [0.0, 0.0, 0.0],
    "joint_angles": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
    "joint_velocities": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
  }'
```

---

## 📁 Project Structure

```
python/
├── train.py               # Main training script
├── train_small.py         # CPU-friendly wrapper
├── train_config_small.json # Small model config
├── launch_gpu_training.sh # GPU training launcher
├── inference.py           # FastAPI inference server
├── test_inference.py      # Inference verification
├── models/
│   └── unet_transformer.py # Model architecture
├── data/
│   └── sensor_simulator.py # Synthetic data generator
└── weights/
    ├── model_best.pt      # Trained checkpoint (256KB)
    └── model_weights.pt   # Weights only (86KB)
```

---

## 🎯 Model Configs

| Config | Device | Time | Params | Val Loss | Use Case |
|--------|--------|------|--------|----------|----------|
| Small  | CPU    | 12s  | 20k    | 0.90     | Testing, CI/CD |
| Medium | GPU    | 30m  | 1.2M   | 0.30     | Production |
| Full   | GPU    | 2h   | 4.5M   | 0.15     | Best performance |

---

## 🔧 Common Issues

### Wrong model architecture in inference.py
```
Error: size mismatch for encoder.0.weight
```
**Fix:** Edit `inference.py` line 135-140 to match your trained model:
- Small: `hidden_dim=32, ff_dim=64, num_heads=2`
- Medium: `hidden_dim=128, ff_dim=256, num_heads=4`
- Full: `hidden_dim=256, ff_dim=512, num_heads=8`

### CUDA out of memory
```
RuntimeError: CUDA out of memory
```
**Fix:** Reduce batch size in `launch_gpu_training.sh`:
- Change `BATCH_SIZE=128` to `BATCH_SIZE=64`

### Module not found
```
ModuleNotFoundError: No module named 'models'
```
**Fix:** Run from `/python` directory:
```bash
cd /path/to/python
python3 train_small.py
```

---

## 📚 Documentation

- **TRAINING.md** - Complete training guide
- **weights/README.md** - Weights documentation
- **README.md** - Full project documentation

---

## 🧪 Testing

```bash
# Unit tests
pytest tests/

# Integration test
python3 test_inference.py

# API test
python3 -c "
import requests
response = requests.get('http://localhost:8000/health')
print(response.json())
"
```

---

## 🐳 Docker Deployment

```bash
# Build
docker build -t fleet-demo .

# Run
docker run -p 8000:8000 fleet-demo

# Test
curl http://localhost:8000/health
```

---

## 📊 Monitoring

Training progress:
```
Epoch 5/50
Training: 100%|██████| 157/157 [00:15<00:00, 10.47it/s, loss=2.34]
Train Loss: 2.3456 | Val Loss: 1.8234 | Val Acc: 0.9800
  ✓ New best model (val_loss: 1.8234)
```

Key metrics:
- **Val Loss** - Lower is better (target: <0.3)
- **Val Acc** - Grasp classification accuracy (target: >99%)
- **Force MSE** - Contact force prediction error (target: <1.0)

---

## 🚨 Support

Issues? Check:
1. Architecture matches between training and inference
2. Weights file exists at expected path
3. All dependencies installed
4. Running from correct directory

For more help, see TRAINING.md or open an issue.

---

**Ready to deploy?** See TRAINING.md for production deployment guide.
