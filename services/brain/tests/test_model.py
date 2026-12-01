import torch

from michael_brain.config import ModelConfig
from michael_brain.model import MichaelTransformer


def tiny_model():
    torch.manual_seed(7)
    config = ModelConfig(d_model=32, n_heads=4, n_layers=2, max_seq_len=16, dropout=0.0)
    model = MichaelTransformer(config)
    model.eval()
    return model


def test_forward_returns_next_token_logits():
    model = tiny_model()
    token_ids = torch.tensor([[257, 65, 66]])
    assert model(token_ids).shape == (1, 3, 258)


def test_future_tokens_do_not_change_past_logits():
    model = tiny_model()
    prefix = torch.tensor([[257, 65]])
    extended = torch.tensor([[257, 65, 66, 67]])
    with torch.inference_mode():
        prefix_logits = model(prefix)
        extended_logits = model(extended)
    assert torch.allclose(prefix_logits, extended_logits[:, :2, :], atol=1e-5)
