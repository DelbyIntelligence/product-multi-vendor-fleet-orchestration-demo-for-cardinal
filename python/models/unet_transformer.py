"""
U-Net Transformer for Behavior Prediction
Real-time prediction of grasp success and contact forces from multi-modal sensor data

Architecture:
- Input: 276 features (256 pressure + 6 IMU + 14 joint state)
- Encoder: 276 → 128 with linear projection
- Multi-Head Self-Attention: 4 heads × 32 dims
- U-Net Skip Connection: encoder → decoder
- Feedforward Network: 128 → 256 → 128
- Decoder: 128 → 11 outputs (grasp prob + forces + nullspace)

Parameters: ~50K for efficient edge deployment
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import math


class MultiHeadSelfAttention(nn.Module):
    """Multi-head self-attention mechanism optimized for single-sequence inference"""

    def __init__(self, hidden_dim=128, num_heads=4, dropout=0.1):
        super().__init__()
        assert hidden_dim % num_heads == 0, "hidden_dim must be divisible by num_heads"

        self.hidden_dim = hidden_dim
        self.num_heads = num_heads
        self.head_dim = hidden_dim // num_heads
        self.scale = math.sqrt(self.head_dim)

        # Linear projections for Q, K, V
        self.q_proj = nn.Linear(hidden_dim, hidden_dim)
        self.k_proj = nn.Linear(hidden_dim, hidden_dim)
        self.v_proj = nn.Linear(hidden_dim, hidden_dim)
        self.out_proj = nn.Linear(hidden_dim, hidden_dim)

        self.dropout = nn.Dropout(dropout)

    def forward(self, x):
        """
        Args:
            x: (batch_size, seq_len, hidden_dim) or (batch_size, hidden_dim)
        Returns:
            (batch_size, seq_len, hidden_dim) or (batch_size, hidden_dim)
        """
        # Handle single vector input
        squeeze = False
        if x.dim() == 2:
            x = x.unsqueeze(1)  # (batch, 1, hidden)
            squeeze = True

        batch_size, seq_len, _ = x.shape

        # Project to Q, K, V
        q = self.q_proj(x)  # (batch, seq_len, hidden)
        k = self.k_proj(x)
        v = self.v_proj(x)

        # Reshape for multi-head attention
        q = q.view(batch_size, seq_len, self.num_heads, self.head_dim).transpose(1, 2)
        k = k.view(batch_size, seq_len, self.num_heads, self.head_dim).transpose(1, 2)
        v = v.view(batch_size, seq_len, self.num_heads, self.head_dim).transpose(1, 2)
        # Now: (batch, num_heads, seq_len, head_dim)

        # Scaled dot-product attention
        scores = torch.matmul(q, k.transpose(-2, -1)) / self.scale  # (batch, heads, seq, seq)
        attn_weights = F.softmax(scores, dim=-1)
        attn_weights = self.dropout(attn_weights)

        # Apply attention to values
        attn_output = torch.matmul(attn_weights, v)  # (batch, heads, seq, head_dim)

        # Concatenate heads
        attn_output = attn_output.transpose(1, 2).contiguous()  # (batch, seq, heads, head_dim)
        attn_output = attn_output.view(batch_size, seq_len, self.hidden_dim)

        # Output projection
        output = self.out_proj(attn_output)

        if squeeze:
            output = output.squeeze(1)

        return output


class FeedForward(nn.Module):
    """Position-wise feedforward network with GELU activation"""

    def __init__(self, hidden_dim=128, ff_dim=256, dropout=0.1):
        super().__init__()
        self.fc1 = nn.Linear(hidden_dim, ff_dim)
        self.fc2 = nn.Linear(ff_dim, hidden_dim)
        self.dropout = nn.Dropout(dropout)

    def forward(self, x):
        x = self.fc1(x)
        x = F.gelu(x)
        x = self.dropout(x)
        x = self.fc2(x)
        x = self.dropout(x)
        return x


class UNetTransformer(nn.Module):
    """
    U-Net Transformer for real-time behavior prediction

    Input dimensions:
    - Pressure grid: 16x16 = 256
    - IMU: 3 accel + 3 gyro = 6
    - Joint state: 7 angles + 7 velocities = 14
    Total: 276 features

    Output dimensions:
    - Grasp success probability: 1
    - Contact forces (xyz): 3
    - Nullspace velocity (7-DOF): 7
    Total: 11 outputs
    """

    def __init__(
        self,
        input_dim=276,
        hidden_dim=128,
        ff_dim=256,
        output_dim=11,
        num_heads=4,
        dropout=0.1
    ):
        super().__init__()

        self.input_dim = input_dim
        self.hidden_dim = hidden_dim
        self.output_dim = output_dim

        # Encoder: project input to hidden dimension
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.GELU(),
            nn.Dropout(dropout)
        )

        # Multi-head self-attention
        self.attention = MultiHeadSelfAttention(
            hidden_dim=hidden_dim,
            num_heads=num_heads,
            dropout=dropout
        )

        # Layer normalization after attention
        self.ln1 = nn.LayerNorm(hidden_dim)

        # Feedforward network
        self.ffn = FeedForward(
            hidden_dim=hidden_dim,
            ff_dim=ff_dim,
            dropout=dropout
        )

        # Layer normalization after FFN
        self.ln2 = nn.LayerNorm(hidden_dim)

        # Decoder: project back to output dimension with skip connection
        self.decoder = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),  # *2 for skip connection
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, output_dim)
        )

        # Initialize weights
        self._init_weights()

    def _init_weights(self):
        """Initialize weights using Xavier uniform"""
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_uniform_(m.weight)
                if m.bias is not None:
                    nn.init.constant_(m.bias, 0)

    def forward(self, x):
        """
        Args:
            x: (batch_size, input_dim) tensor of sensor data
        Returns:
            (batch_size, output_dim) tensor of predictions
        """
        # Encoder with skip connection
        encoded = self.encoder(x)  # (batch, hidden)
        skip = encoded  # Save for U-Net skip connection

        # Self-attention with residual
        attn_out = self.attention(encoded)
        encoded = self.ln1(encoded + attn_out)

        # Feedforward with residual
        ffn_out = self.ffn(encoded)
        encoded = self.ln2(encoded + ffn_out)

        # Decoder with skip connection (U-Net architecture)
        concatenated = torch.cat([encoded, skip], dim=-1)  # (batch, hidden*2)
        output = self.decoder(concatenated)

        return output

    def predict(self, sensor_data):
        """
        Convenience method for inference

        Args:
            sensor_data: dict with keys 'pressure', 'imu', 'joint_angles', 'joint_velocities'
        Returns:
            dict with keys 'grasp_success', 'contact_force', 'nullspace_velocity'
        """
        self.eval()
        with torch.no_grad():
            # Flatten input
            pressure = sensor_data['pressure'].flatten()  # (256,)
            imu = torch.cat([sensor_data['accel'], sensor_data['gyro']])  # (6,)
            joint_state = torch.cat([
                sensor_data['joint_angles'],
                sensor_data['joint_velocities']
            ])  # (14,)

            x = torch.cat([pressure, imu, joint_state])  # (276,)
            x = x.unsqueeze(0)  # (1, 276)

            # Forward pass
            output = self(x)  # (1, 11)
            output = output.squeeze(0)  # (11,)

            # Parse output
            grasp_success = torch.sigmoid(output[0])  # Probability [0, 1]
            contact_force = output[1:4]  # Forces (xyz)
            nullspace_velocity = output[4:11]  # 7-DOF joint velocities

            return {
                'grasp_success': grasp_success.item(),
                'contact_force': contact_force.cpu().numpy(),
                'nullspace_velocity': nullspace_velocity.cpu().numpy()
            }

    def count_parameters(self):
        """Count trainable parameters"""
        return sum(p.numel() for p in self.parameters() if p.requires_grad)


def create_model(device='cpu'):
    """Factory function to create model"""
    model = UNetTransformer(
        input_dim=276,
        hidden_dim=128,
        ff_dim=256,
        output_dim=11,
        num_heads=4,
        dropout=0.1
    )
    model = model.to(device)
    print(f"Model created with {model.count_parameters():,} parameters")
    return model


if __name__ == '__main__':
    # Test model
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    model = create_model(device)

    # Test forward pass
    batch_size = 32
    x = torch.randn(batch_size, 276).to(device)
    output = model(x)

    print(f"Input shape: {x.shape}")
    print(f"Output shape: {output.shape}")
    print(f"Model parameters: {model.count_parameters():,}")

    # Test inference
    sensor_data = {
        'pressure': torch.randn(16, 16),
        'accel': torch.randn(3),
        'gyro': torch.randn(3),
        'joint_angles': torch.randn(7),
        'joint_velocities': torch.randn(7)
    }

    prediction = model.predict(sensor_data)
    print(f"\nInference test:")
    print(f"Grasp success: {prediction['grasp_success']:.3f}")
    print(f"Contact force: {prediction['contact_force']}")
    print(f"Nullspace velocity: {prediction['nullspace_velocity']}")
