"""Download the vision model (99 MB). Add --text for the text encoder, needed only to change the prompts."""
import argparse, hashlib, pathlib, urllib.request

BASE = "https://huggingface.co/Xenova/siglip-base-patch16-224/resolve/main/"
OUT = pathlib.Path(__file__).resolve().parents[1] / "models"
FILES = [("onnx/vision_model_quantized.onnx", "siglip_vision_int8.onnx", "ef14a954f3d57e1806666432bd9785004c1dc27100aa260eee0cb0f10a5de058")]
TEXT = [("onnx/text_model_quantized.onnx", "siglip_text_int8.onnx", "ad0329b1f35acc66d8953ff2559ce358da8eb0a7011794cf951523d63a4dbce2"),
        ("tokenizer.json", "siglip_tokenizer.json", "4a17c975210be5ab4c36b47d8dae4eefb866dbfb1e676e394aad85dc30a3ae08")]


def digest(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


ap = argparse.ArgumentParser()
ap.add_argument("--text", action="store_true")
OUT.mkdir(exist_ok=True)
for remote, name, sha in FILES + (TEXT if ap.parse_args().text else []):
    dest = OUT / name
    if dest.exists() and digest(dest) == sha:
        print("ok      ", name)
        continue
    print("fetching", name, flush=True)
    tmp = dest.with_suffix(".part")
    urllib.request.urlretrieve(BASE + remote, tmp)
    if digest(tmp) != sha:
        tmp.unlink()
        raise SystemExit(f"{name}: checksum mismatch, file discarded")
    tmp.rename(dest)
print("Done.")
