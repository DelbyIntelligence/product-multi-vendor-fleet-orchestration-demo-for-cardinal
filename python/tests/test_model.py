"""
Unit tests for U-Net Transformer model
"""

import pytest
import torch
import numpy as np

import sys
sys.path.insert(0, '..')

from models.unet_transformer import (
    UNetTransformer,
    MultiHeadSelfAttention,
    FeedForward,
    create_model
)


class TestMultiHeadSelfAttention:
    """Test multi-head self-attention mechanism"""

    def test_initialization(self):
        """Test attention layer initialization"""
        attn = MultiHeadSelfAttention(hidden_dim=128, num_heads=4)
        assert attn.hidden_dim == 128
        assert attn.num_heads == 4
        assert attn.head_dim == 32

    def test_forward_pass_single_vector(self):
        """Test forward pass with single vector input"""
        attn = MultiHeadSelfAttention(hidden_dim=128, num_heads=4)
        x = torch.randn(8, 128)  # (batch, hidden)
        output = attn(x)
        assert output.shape == (8, 128)

    def test_forward_pass_sequence(self):
        """Test forward pass with sequence input"""
        attn = MultiHeadSelfAttention(hidden_dim=128, num_heads=4)
        x = torch.randn(8, 10, 128)  # (batch, seq_len, hidden)
        output = attn(x)
        assert output.shape == (8, 10, 128)

    def test_output_bounds(self):
        """Test that outputs are not NaN or inf"""
        attn = MultiHeadSelfAttention(hidden_dim=128, num_heads=4)
        x = torch.randn(8, 128)
        output = attn(x)
        assert not torch.isnan(output).any()
        assert not torch.isinf(output).any()


class TestFeedForward:
    """Test feedforward network"""

    def test_initialization(self):
        """Test FFN initialization"""
        ffn = FeedForward(hidden_dim=128, ff_dim=256)
        assert ffn.fc1.in_features == 128
        assert ffn.fc1.out_features == 256
        assert ffn.fc2.in_features == 256
        assert ffn.fc2.out_features == 128

    def test_forward_pass(self):
        """Test FFN forward pass"""
        ffn = FeedForward(hidden_dim=128, ff_dim=256)
        x = torch.randn(8, 128)
        output = ffn(x)
        assert output.shape == (8, 128)


class TestUNetTransformer:
    """Test full U-Net Transformer model"""

    def test_initialization(self):
        """Test model initialization"""
        model = UNetTransformer(
            input_dim=276,
            hidden_dim=128,
            output_dim=11
        )
        assert model.input_dim == 276
        assert model.hidden_dim == 128
        assert model.output_dim == 11

    def test_forward_pass(self):
        """Test forward pass with correct input shape"""
        model = UNetTransformer(input_dim=276, output_dim=11)
        x = torch.randn(32, 276)
        output = model(x)
        assert output.shape == (32, 11)

    def test_single_sample_inference(self):
        """Test inference with single sample"""
        model = UNetTransformer(input_dim=276, output_dim=11)
        x = torch.randn(1, 276)
        output = model(x)
        assert output.shape == (1, 11)

    def test_output_bounds(self):
        """Test that outputs are finite"""
        model = UNetTransformer(input_dim=276, output_dim=11)
        x = torch.randn(32, 276)
        output = model(x)
        assert not torch.isnan(output).any()
        assert not torch.isinf(output).any()

    def test_parameter_count(self):
        """Test parameter count is within expected range"""
        model = UNetTransformer(
            input_dim=276,
            hidden_dim=128,
            ff_dim=256,
            output_dim=11,
            num_heads=4
        )
        param_count = model.count_parameters()
        # Should be around 50K parameters
        assert 40_000 < param_count < 200_000

    def test_gradient_flow(self):
        """Test that gradients flow through the model"""
        model = UNetTransformer(input_dim=276, output_dim=11)
        x = torch.randn(8, 276, requires_grad=True)
        output = model(x)
        loss = output.sum()
        loss.backward()

        # Check that gradients exist
        for param in model.parameters():
            assert param.grad is not None

    def test_predict_method(self):
        """Test predict convenience method"""
        model = UNetTransformer(input_dim=276, output_dim=11)

        sensor_data = {
            'pressure': torch.randn(16, 16),
            'accel': torch.randn(3),
            'gyro': torch.randn(3),
            'joint_angles': torch.randn(7),
            'joint_velocities': torch.randn(7)
        }

        prediction = model.predict(sensor_data)

        assert 'grasp_success' in prediction
        assert 'contact_force' in prediction
        assert 'nullspace_velocity' in prediction

        assert 0 <= prediction['grasp_success'] <= 1
        assert len(prediction['contact_force']) == 3
        assert len(prediction['nullspace_velocity']) == 7

    def test_create_model_factory(self):
        """Test factory function"""
        model = create_model(device='cpu')
        assert isinstance(model, UNetTransformer)
        assert next(model.parameters()).device.type == 'cpu'

    def test_model_eval_mode(self):
        """Test model in eval mode"""
        model = UNetTransformer(input_dim=276, output_dim=11)
        model.eval()

        x = torch.randn(8, 276)
        output1 = model(x)
        output2 = model(x)

        # Outputs should be deterministic in eval mode
        assert torch.allclose(output1, output2)

    def test_model_train_mode(self):
        """Test model in train mode with dropout"""
        model = UNetTransformer(input_dim=276, output_dim=11, dropout=0.5)
        model.train()

        x = torch.randn(1, 276)
        # Multiple forward passes should be different due to dropout
        outputs = [model(x) for _ in range(10)]

        # At least some outputs should be different
        all_same = all(torch.allclose(outputs[0], out) for out in outputs[1:])
        assert not all_same

    def test_batch_size_invariance(self):
        """Test that batch size doesn't affect per-sample predictions"""
        model = UNetTransformer(input_dim=276, output_dim=11)
        model.eval()

        # Single sample
        x_single = torch.randn(1, 276)
        output_single = model(x_single)

        # Batch of same sample repeated
        x_batch = x_single.repeat(8, 1)
        output_batch = model(x_batch)

        # All outputs should be the same
        for i in range(8):
            assert torch.allclose(output_single[0], output_batch[i], atol=1e-6)


class TestModelPersistence:
    """Test model saving and loading"""

    def test_save_and_load_state_dict(self, tmp_path):
        """Test saving and loading model weights"""
        model1 = UNetTransformer(input_dim=276, output_dim=11)

        # Save weights
        save_path = tmp_path / "model.pt"
        torch.save(model1.state_dict(), save_path)

        # Load into new model
        model2 = UNetTransformer(input_dim=276, output_dim=11)
        model2.load_state_dict(torch.load(save_path))

        # Test that predictions are identical
        model1.eval()
        model2.eval()

        x = torch.randn(8, 276)
        output1 = model1(x)
        output2 = model2(x)

        assert torch.allclose(output1, output2)

    def test_save_and_load_full_checkpoint(self, tmp_path):
        """Test saving and loading full checkpoint"""
        model = UNetTransformer(input_dim=276, output_dim=11)
        optimizer = torch.optim.Adam(model.parameters())

        # Save checkpoint
        save_path = tmp_path / "checkpoint.pt"
        checkpoint = {
            'model_state_dict': model.state_dict(),
            'optimizer_state_dict': optimizer.state_dict(),
            'epoch': 10,
            'loss': 0.5
        }
        torch.save(checkpoint, save_path)

        # Load checkpoint
        loaded = torch.load(save_path)
        assert 'model_state_dict' in loaded
        assert 'optimizer_state_dict' in loaded
        assert loaded['epoch'] == 10
        assert loaded['loss'] == 0.5


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
