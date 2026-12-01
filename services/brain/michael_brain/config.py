from dataclasses import asdict, dataclass


@dataclass
class ModelConfig:
    vocab_size: int = 258
    d_model: int = 256
    n_heads: int = 4
    n_layers: int = 4
    max_seq_len: int = 512
    dropout: float = 0.1

    def to_dict(self) -> dict:
        return asdict(self)
