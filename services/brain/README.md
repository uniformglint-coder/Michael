# MICHAEL Brain

This service is MICHAEL's first independently owned model implementation. It contains a decoder-only causal Transformer, a transparent UTF-8 byte tokenizer, a from-scratch training loop, checkpoint loading, and a private inference API. It does not call an external model provider and does not download pretrained weights.

## Important reality check

The included 4-layer baseline is a small research/engineering starting point. A randomly initialized model is not knowledgeable or useful until trained. This code proves the model lifecycle and gives MICHAEL ownership of its architecture and weights; it does **not** magically create frontier-level intelligence. Capable training requires a carefully licensed and curated corpus, substantial GPU compute, evaluation, safety work, and repeated training runs. Do not expose an untrained checkpoint as a functioning assistant.

## Install and train

Python 3.12+ is recommended. Install requirements.txt, place permitted UTF-8 .txt training material under a local data directory, then run:

~~~bash
python -m michael_brain.train --data ./data --output ./artifacts/michael.pt --steps 2000
~~~

Start inference after a checkpoint exists:

~~~bash
MICHAEL_MODEL_PATH=./artifacts/michael.pt MICHAEL_BRAIN_TOKEN=<same-private-token-as-api> uvicorn michael_brain.server:app --host 0.0.0.0 --port 8100
~~~

The checkpoint is a private model artifact and must not be committed to the public repository. Use a persistent volume or private object storage for deployment.

## API

- GET /health reports whether a checkpoint is loaded.
- POST /v1/generate accepts ordered role/content messages and generation settings.
- Requests return HTTP 503 until a trained checkpoint is loaded.

## Current limitations

- Byte-level tokenization is simple and inefficient compared with a trained subword tokenizer.
- This baseline has no instruction tuning, preference tuning, retrieval training, multimodal support, or robust evaluation suite.
- Training uses a simple next-token objective and is intended to validate the end-to-end pipeline.
