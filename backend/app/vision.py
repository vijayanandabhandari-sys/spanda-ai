"""Zero-shot civic issue recognition with SigLIP (Apache-2.0) on ONNX Runtime.

Only the image encoder runs here. The label prompts were encoded ahead of time by
scripts/build_text_embeddings.py, so the runtime needs one ~99 MB file and no GPU.
"""
import threading

import numpy as np
from PIL import Image

from .config import DATA, settings

# Set from the score ranges of the evaluation photos; see docs/RESEARCH.md for results and limits.
CLEAR, POSSIBLE, MARGIN = 0.075, 0.045, 0.012

_lock = threading.Lock()
_session = None
_labels = None


class ModelUnavailable(RuntimeError):
    pass


def _load():
    global _session, _labels
    with _lock:
        if _session is None:
            if not settings.model_path.exists():
                raise ModelUnavailable("Vision model missing. Run scripts/download_models.py")
            import onnxruntime as ort
            opts = ort.SessionOptions()
            opts.intra_op_num_threads = 4
            opts.enable_cpu_mem_arena = False  # keeps resident memory low on 8 GB machines
            _session = ort.InferenceSession(str(settings.model_path), opts, providers=["CPUExecutionProvider"])
            pack = np.load(DATA / "vision_text_embeddings.npz")
            _labels = (pack["embeddings"], [str(c) for c in pack["categories"]])
    return _session, _labels


def available():
    return settings.model_path.exists()


def embed(image: Image.Image) -> np.ndarray:
    session, _ = _load()
    x = np.asarray(image.convert("RGB").resize((224, 224), Image.Resampling.BICUBIC), np.float32) / 127.5 - 1
    names = [o.name for o in session.get_outputs()]
    out = session.run(["pooler_output"] if "pooler_output" in names else None, {"pixel_values": x.transpose(2, 0, 1)[None]})[0][0]
    return (out / np.linalg.norm(out)).astype(np.float32)


def classify(embedding: np.ndarray) -> dict:
    """Return the best category with a plain-language certainty, never a fake percentage."""
    _, (text, cats) = _load()
    sims = text @ embedding
    best = {}
    for c, s in zip(cats, sims):
        best[c] = max(best.get(c, -1.0), float(s))
    ranked = sorted(best.items(), key=lambda kv: -kv[1])
    top, score = ranked[0]
    margin = score - ranked[1][1]
    if top == "none" or score < POSSIBLE:
        certainty = "unsure"
    elif score >= CLEAR and margin >= MARGIN:
        certainty = "clear"
    else:
        certainty = "possible"
    alternatives = [c for c, s in ranked if c not in ("none", top) and s >= POSSIBLE][:2]
    return {"category": None if certainty == "unsure" else top, "certainty": certainty,
            "alternatives": alternatives, "scores": {c: round(s, 4) for c, s in ranked},
            "model": "siglip-base-patch16-224-int8"}
