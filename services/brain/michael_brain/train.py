"""Train MICHAEL's small-from-scratch baseline on a local text corpus."""
import argparse
from pathlib import Path

import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset

from .config import ModelConfig
from .model import MichaelTransformer
from .tokenizer import ByteTokenizer


class TokenWindows(Dataset):
    def __init__(self, tokens: list[int], seq_len: int):
        self.tokens = torch.tensor(tokens, dtype=torch.long)
        self.seq_len = seq_len

    def __len__(self) -> int:
        return max(0, len(self.tokens) - self.seq_len - 1)

    def __getitem__(self, index: int):
        window = self.tokens[index:index + self.seq_len + 1]
        return window[:-1], window[1:]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True, help="Directory containing UTF-8 .txt training files")
    parser.add_argument("--output", default="artifacts/michael.pt")
    parser.add_argument("--steps", type=int, default=2000)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--seq-len", type=int, default=512)
    parser.add_argument("--learning-rate", type=float, default=3e-4)
    args = parser.parse_args()

    paths = sorted(Path(args.data).rglob("*.txt"))
    if not paths:
        raise SystemExit(f"No .txt training files found under {args.data}")
    corpus = "\n\n".join(path.read_text(encoding="utf-8") for path in paths)
    tokenizer = ByteTokenizer()
    token_ids = tokenizer.encode(corpus)
    dataset = TokenWindows(token_ids, args.seq_len)
    if len(dataset) < args.batch_size:
        raise SystemExit("Training corpus is too small for the selected batch size and sequence length.")
    loader = DataLoader(dataset, batch_size=args.batch_size, shuffle=True, drop_last=True)

    config = ModelConfig(max_seq_len=args.seq_len)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = MichaelTransformer(config).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.learning_rate, weight_decay=0.1)
    model.train()
    step = 0
    while step < args.steps:
        for inputs, targets in loader:
            inputs, targets = inputs.to(device), targets.to(device)
            optimizer.zero_grad(set_to_none=True)
            logits = model(inputs)
            loss = F.cross_entropy(logits.reshape(-1, config.vocab_size), targets.reshape(-1))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            step += 1
            if step == 1 or step % 50 == 0:
                print(f"step={step} loss={loss.item():.4f} device={device}")
            if step >= args.steps:
                break

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"config": config.to_dict(), "state_dict": model.cpu().state_dict(), "step": step}, output)
    print(f"Saved MICHAEL checkpoint to {output}")


if __name__ == "__main__":
    main()
