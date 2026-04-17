#!/bin/bash
################################################################################
# GPU Training Launch Script for Multi-Vendor Fleet Orchestration Demo
#
# INSTANCE REQUIREMENTS:
# - GPU: NVIDIA A10G, A100, or V100 (minimum 16GB VRAM)
# - vCPUs: 8+ cores
# - RAM: 32GB+ system memory
# - Storage: 50GB+ SSD (for data generation and checkpoints)
# - OS: Ubuntu 20.04+ or Amazon Linux 2
#
# RECOMMENDED AWS EC2 INSTANCES:
# - g5.2xlarge   - 1x A10G (24GB), 8 vCPUs, 32GB RAM - $1.21/hr  [RECOMMENDED]
# - g5.4xlarge   - 1x A10G (24GB), 16 vCPUs, 64GB RAM - $1.63/hr [BEST PERFORMANCE]
# - p3.2xlarge   - 1x V100 (16GB), 8 vCPUs, 61GB RAM - $3.06/hr  [LEGACY]
# - p4d.24xlarge - 8x A100 (40GB), 96 vCPUs, 1152GB RAM - $32.77/hr [OVERKILL]
#
# SETUP INSTRUCTIONS:
# 1. Launch GPU instance with CUDA-enabled AMI (Ubuntu 20.04 + CUDA 11.8+)
# 2. Clone repository: git clone <repo-url>
# 3. Install dependencies: ./setup_gpu_environment.sh
# 4. Run this script: ./launch_gpu_training.sh [--full|--medium|--small]
#
# EXPECTED TRAINING TIMES (on g5.2xlarge):
# - Small config:  ~5 minutes  (500 samples, 5 epochs)
# - Medium config: ~30 minutes (10k samples, 20 epochs)
# - Full config:   ~2 hours    (50k samples, 50 epochs)
################################################################################

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Default config
CONFIG="medium"
if [[ $# -gt 0 ]]; then
    CONFIG="$1"
fi

echo -e "${GREEN}================================================================================================${NC}"
echo -e "${GREEN}GPU TRAINING LAUNCHER - Multi-Vendor Fleet Orchestration Demo${NC}"
echo -e "${GREEN}================================================================================================${NC}"
echo ""

################################################################################
# 1. Environment Check
################################################################################

echo -e "${YELLOW}[1/6] Checking environment...${NC}"

# Check CUDA
if ! command -v nvidia-smi &> /dev/null; then
    echo -e "${RED}ERROR: nvidia-smi not found. Is NVIDIA driver installed?${NC}"
    exit 1
fi

# Check GPU availability
GPU_COUNT=$(nvidia-smi --query-gpu=count --format=csv,noheader | head -1)
if [[ $GPU_COUNT -eq 0 ]]; then
    echo -e "${RED}ERROR: No GPUs detected${NC}"
    exit 1
fi

# Display GPU info
echo -e "${GREEN}✓ GPU detected:${NC}"
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader

# Check Python and PyTorch
if ! python3 -c "import torch; assert torch.cuda.is_available(), 'CUDA not available in PyTorch'" 2>/dev/null; then
    echo -e "${RED}ERROR: PyTorch CUDA not available. Please install PyTorch with CUDA support:${NC}"
    echo "pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118"
    exit 1
fi

TORCH_VERSION=$(python3 -c "import torch; print(torch.__version__)")
CUDA_VERSION=$(python3 -c "import torch; print(torch.version.cuda)")
echo -e "${GREEN}✓ PyTorch ${TORCH_VERSION} with CUDA ${CUDA_VERSION}${NC}"

################################################################################
# 2. Configuration Selection
################################################################################

echo ""
echo -e "${YELLOW}[2/6] Loading configuration: ${CONFIG}${NC}"

case "$CONFIG" in
    small)
        TRAIN_SAMPLES=500
        VAL_SAMPLES=100
        BATCH_SIZE=32
        EPOCHS=5
        HIDDEN_DIM=64
        FF_DIM=128
        NUM_HEADS=4
        PATIENCE=3
        echo "Small config: Quick validation run"
        ;;
    medium)
        TRAIN_SAMPLES=10000
        VAL_SAMPLES=2000
        BATCH_SIZE=128
        EPOCHS=20
        HIDDEN_DIM=128
        FF_DIM=256
        NUM_HEADS=4
        PATIENCE=5
        echo "Medium config: Standard training"
        ;;
    full)
        TRAIN_SAMPLES=50000
        VAL_SAMPLES=10000
        BATCH_SIZE=256
        EPOCHS=50
        HIDDEN_DIM=256
        FF_DIM=512
        NUM_HEADS=8
        PATIENCE=10
        echo "Full config: Production model"
        ;;
    *)
        echo -e "${RED}ERROR: Unknown config '$CONFIG'. Use: small, medium, or full${NC}"
        exit 1
        ;;
esac

################################################################################
# 3. Create Output Directory
################################################################################

echo ""
echo -e "${YELLOW}[3/6] Preparing output directory...${NC}"

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
OUTPUT_DIR="./weights/gpu_run_${CONFIG}_${TIMESTAMP}"
mkdir -p "$OUTPUT_DIR"

echo -e "${GREEN}✓ Output directory: ${OUTPUT_DIR}${NC}"

################################################################################
# 4. Generate Training Summary
################################################################################

echo ""
echo -e "${YELLOW}[4/6] Training configuration:${NC}"
cat << EOF
  Config preset:     $CONFIG
  Training samples:  $TRAIN_SAMPLES
  Validation samples: $VAL_SAMPLES
  Batch size:        $BATCH_SIZE
  Epochs:            $EPOCHS
  Hidden dim:        $HIDDEN_DIM
  Feedforward dim:   $FF_DIM
  Attention heads:   $NUM_HEADS
  Early stop patience: $PATIENCE
  Output directory:  $OUTPUT_DIR
EOF

# Estimate training time
if [[ "$CONFIG" == "small" ]]; then
    EST_TIME="5-10 minutes"
elif [[ "$CONFIG" == "medium" ]]; then
    EST_TIME="30-45 minutes"
else
    EST_TIME="2-3 hours"
fi

echo ""
echo -e "${YELLOW}Estimated training time: ${EST_TIME}${NC}"

################################################################################
# 5. Confirm and Start
################################################################################

echo ""
read -p "Start training? (y/N) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Training cancelled."
    exit 0
fi

echo ""
echo -e "${YELLOW}[5/6] Starting training...${NC}"
echo ""

# Run training with full config
python3 train.py \
    --train-samples "$TRAIN_SAMPLES" \
    --val-samples "$VAL_SAMPLES" \
    --batch-size "$BATCH_SIZE" \
    --epochs "$EPOCHS" \
    --hidden-dim "$HIDDEN_DIM" \
    --ff-dim "$FF_DIM" \
    --num-heads "$NUM_HEADS" \
    --dropout 0.1 \
    --lr 1e-3 \
    --weight-decay 1e-4 \
    --patience "$PATIENCE" \
    --grasp-weight 2.0 \
    --force-weight 1.0 \
    --nullspace-weight 0.5 \
    --output-dir "$OUTPUT_DIR" \
    --num-workers 8 \
    --seed 42

TRAIN_EXIT_CODE=$?

################################################################################
# 6. Post-Training
################################################################################

echo ""
echo -e "${YELLOW}[6/6] Training complete!${NC}"

if [[ $TRAIN_EXIT_CODE -eq 0 ]]; then
    echo -e "${GREEN}✓ Training succeeded${NC}"

    # Check for output files
    if [[ -f "$OUTPUT_DIR/best.pt" ]]; then
        echo -e "${GREEN}✓ Best model saved: $OUTPUT_DIR/best.pt${NC}"

        # Copy to standard weights location for inference
        mkdir -p ./weights
        cp "$OUTPUT_DIR/best.pt" ./weights/model_best.pt
        cp "$OUTPUT_DIR/model_weights.pt" ./weights/model_weights.pt 2>/dev/null || true
        echo -e "${GREEN}✓ Weights copied to ./weights/ for inference${NC}"
    fi

    if [[ -f "$OUTPUT_DIR/history.json" ]]; then
        echo -e "${GREEN}✓ Training history: $OUTPUT_DIR/history.json${NC}"
    fi

    echo ""
    echo -e "${GREEN}================================================================================================${NC}"
    echo -e "${GREEN}TRAINING COMPLETE - NEXT STEPS${NC}"
    echo -e "${GREEN}================================================================================================${NC}"
    echo ""
    echo "1. Test inference:"
    echo "   python3 inference.py --model-path ./weights/model_best.pt"
    echo ""
    echo "2. Visualize training:"
    echo "   python3 visualize_training.py --history $OUTPUT_DIR/history.json"
    echo ""
    echo "3. Deploy to production:"
    echo "   docker build -t fleet-demo ."
    echo "   docker run -p 8000:8000 fleet-demo"
    echo ""
else
    echo -e "${RED}✗ Training failed with exit code $TRAIN_EXIT_CODE${NC}"
    echo "Check logs above for errors"
    exit $TRAIN_EXIT_CODE
fi
