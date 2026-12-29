"""Encode data/vision_prompts.json into data/vision_text_embeddings.npz. Run after editing the prompts."""
import json, pathlib
import numpy as np, onnxruntime as ort
from tokenizers import Tokenizer

ROOT = pathlib.Path(__file__).resolve().parents[1]
prompts = json.loads((ROOT / "data/vision_prompts.json").read_text())
pairs = [(c, p) for c, ps in prompts.items() for p in ps]
tok = Tokenizer.from_file(str(ROOT / "models/siglip_tokenizer.json"))
ids = [[i for i in tok.encode(p).ids if i != 1] + [1] for _, p in pairs]
ids = np.array([(i + [1] * 64)[:64] for i in ids], np.int64)
s = ort.InferenceSession(str(ROOT / "models/siglip_text_int8.onnx"))
out = s.run(["pooler_output"], {"input_ids": ids})[0]
out /= np.linalg.norm(out, axis=1, keepdims=True)
np.savez(ROOT / "data/vision_text_embeddings.npz", embeddings=out.astype(np.float32), categories=np.array([c for c, _ in pairs]))
print(out.shape)
