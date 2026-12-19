"""Package Megazeka v5 data, challenges, lexicon and src code into G:/Drive'ım/megazeka-v5/data/."""
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DRIVE_DATA = Path("G:/Drive'ım/megazeka-v5/data")


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def copy_verified(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    s_hash, d_hash = sha256(src), sha256(dst)
    assert s_hash == d_hash, f"SHA-256 mismatch: {src} -> {dst}"
    return {"file": dst.name, "bytes": dst.stat().st_size, "sha256": d_hash}


def build_src_zip(dst_zip):
    dst_zip.parent.mkdir(parents=True, exist_ok=True)
    src_root = ROOT / "src"
    with zipfile.ZipFile(dst_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(src_root.rglob("*.py")):
            if "__pycache__" in p.parts:
                continue
            zf.write(p, p.relative_to(ROOT).as_posix())
    return {"file": dst_zip.name, "bytes": dst_zip.stat().st_size, "sha256": sha256(dst_zip)}


def main():
    DRIVE_DATA.mkdir(parents=True, exist_ok=True)
    manifest = {"files": [], "challenges": []}

    manifest["files"].append(copy_verified(ROOT / "data/v5/train.jsonl.gz", DRIVE_DATA / "train.jsonl.gz"))
    manifest["files"].append(copy_verified(ROOT / "data/v5/validation.jsonl.gz", DRIVE_DATA / "validation.jsonl.gz"))
    manifest["files"].append(copy_verified(ROOT / "data/v5/metadata.json", DRIVE_DATA / "metadata.json"))
    manifest["files"].append(copy_verified(ROOT / "data/processed/test.jsonl.gz", DRIVE_DATA / "test.jsonl.gz"))

    lex_cache = ROOT / "data/lexicon.json.gz"
    if lex_cache.exists():
        manifest["files"].append(copy_verified(lex_cache, DRIVE_DATA / "lexicon.json.gz"))

    manifest["files"].append(build_src_zip(DRIVE_DATA / "src_megazeka.zip"))

    chal_dir = DRIVE_DATA / "challenges"
    chal_dir.mkdir(parents=True, exist_ok=True)
    for cpath in sorted((ROOT / "evaluation").glob("challenge*.jsonl")):
        manifest["challenges"].append(copy_verified(cpath, chal_dir / cpath.name))

    (DRIVE_DATA / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
