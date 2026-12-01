from michael_brain.tokenizer import ByteTokenizer


def test_tokenizer_round_trip():
    tokenizer = ByteTokenizer()
    original = "MICHAEL — its own intelligence."
    assert tokenizer.decode(tokenizer.encode(original)) == original


def test_special_tokens_are_outside_byte_range():
    tokenizer = ByteTokenizer()
    assert tokenizer.eos_id == 256
    assert tokenizer.bos_id == 257
    assert tokenizer.vocab_size == 258
