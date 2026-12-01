"""A transparent UTF-8 byte tokenizer; no hosted tokenizer or API required."""


class ByteTokenizer:
    byte_vocab_size = 256
    eos_id = 256
    bos_id = 257
    vocab_size = 258

    def encode(self, text: str, add_special_tokens: bool = True) -> list[int]:
        tokens = list(text.encode("utf-8"))
        return ([self.bos_id] + tokens + [self.eos_id]) if add_special_tokens else tokens

    def decode(self, tokens: list[int]) -> str:
        raw = bytes(token for token in tokens if 0 <= token < self.byte_vocab_size)
        return raw.decode("utf-8", errors="replace")
