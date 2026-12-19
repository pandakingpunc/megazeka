"""Generate the self-contained Megazeka v5 Colab L4 training & evaluation notebook.

Writes:
  - colab/megazeka_v5_l4.ipynb (in repo)
  - G:/Drive'ım/Colab Notebooks/megazeka_v5_l4.ipynb (when --sync-drive is passed)
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DRIVE_ROOT = Path("G:/Drive'ım")


def md_cell(text):
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": [line + "\n" for line in text.strip("\n").splitlines()],
    }


def code_cell(code):
    lines = code.strip("\n").splitlines()
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [line + ("\n" if i < len(lines) - 1 else "") for i, line in enumerate(lines)],
    }


TRAIN_SCRIPT = r'''"""Megazeka v5 ByT5-base LoRA r=64 trainer for Colab L4 (bf16, bucketed batching, cosine LR)."""
import gzip
import json
import math
import os
from pathlib import Path
import random
import shutil
import sys
import time
import traceback
import numpy as np
import torch
from peft import LoraConfig, PeftModel, TaskType, get_peft_model
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

DRIVE_DIR = Path("/content/drive/MyDrive/megazeka-v5")
DATA_DIR = DRIVE_DIR / "data"
CKPT_DIR = DRIVE_DIR / "checkpoints"
LOG_DIR = DRIVE_DIR / "logs"
LOCAL_WORK = Path("/content/work")
LOG_FILE = LOG_DIR / "train_log.txt"
HIST_FILE = LOG_DIR / "history.jsonl"
DONE_FILE = LOG_DIR / "train_done.json"
ERR_FILE = LOG_DIR / "error.txt"

CONFIG = {
    "version": "v5",
    "base_name": "google/byt5-base",
    "base": "models/base-byt5-base",
    "rank": 64,
    "lora_alpha": 128,
    "lora_dropout": 0.05,
    "target_modules": "all-linear",
    "epochs": 2.5,
    "batch_size": 16,
    "gradient_accumulation": 2,
    "eval_batch_size": 64,
    "learning_rate": 4e-4,
    "min_lr_ratio": 0.1,
    "warmup_ratio": 0.03,
    "weight_decay": 0.01,
    "eval_every": 1000,
    "patience": 6,
    "seed": 5000,
    "max_bytes": 176,
}


def log(msg):
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
        f.flush()
        os.fsync(f.fileno())


def read_jsonl_gz(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def save_checkpoint(model, optimizer, config, state, name):
    CKPT_DIR.mkdir(parents=True, exist_ok=True)
    tmp = LOCAL_WORK / f"tmp-{name}"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(tmp, safe_serialization=True)
    (tmp / "training_config.json").write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    (tmp / "state.json").write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    if optimizer is not None:
        torch.save({
            "optimizer": optimizer.state_dict(),
            "random": random.getstate(),
            "numpy": np.random.get_state(),
            "torch": torch.get_rng_state(),
            "cuda": torch.cuda.get_rng_state_all() if torch.cuda.is_available() else [],
        }, tmp / "resume.pt")
    dst = CKPT_DIR / name
    stage = CKPT_DIR / f".stage-{name}"
    if stage.exists():
        shutil.rmtree(stage)
    shutil.copytree(tmp, stage)
    if dst.exists():
        shutil.rmtree(dst)
    stage.rename(dst)
    shutil.rmtree(tmp, ignore_errors=True)


def build_epoch_batches(lengths, eff_batch, seed, epoch):
    """Bucketed length-sorted batching: minimizes padding waste while keeping stochastic order."""
    rng = random.Random(seed + epoch * 1009)
    n = len(lengths)
    indices = list(range(n))
    rng.shuffle(indices)
    pool_size = eff_batch * 64
    batches = []
    for start in range(0, n, pool_size):
        chunk = indices[start:start + pool_size]
        chunk.sort(key=lambda idx: lengths[idx])
        for b in range(0, len(chunk), eff_batch):
            grp = chunk[b:b + eff_batch]
            if len(grp) == eff_batch:
                batches.append(grp)
    rng.shuffle(batches)
    return batches


def lr_at(step, total_steps, base_lr, warmup_steps, min_lr_ratio):
    if step <= warmup_steps:
        return base_lr * (step / max(1, warmup_steps))
    progress = min(1.0, (step - warmup_steps) / max(1, total_steps - warmup_steps))
    cosine = 0.5 * (1.0 + math.cos(math.pi * progress))
    return base_lr * (min_lr_ratio + (1.0 - min_lr_ratio) * cosine)


def run_training():
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    LOCAL_WORK.mkdir(parents=True, exist_ok=True)
    if ERR_FILE.exists():
        ERR_FILE.unlink()
    if DONE_FILE.exists():
        DONE_FILE.unlink()

    assert torch.cuda.is_available(), "CUDA GPU yok!"
    gpu = torch.cuda.get_device_name(0)
    assert torch.cuda.is_bf16_supported(), f"BF16 desteklenmiyor ({gpu}) — L4 gerekli!"
    torch.backends.cuda.matmul.allow_tf32 = True
    torch.backends.cudnn.allow_tf32 = True
    log(f"GPU: {gpu} | VRAM: {torch.cuda.get_device_properties(0).total_memory/1e9:.1f} GB | BF16: True")

    # Copy compressed data to fast local SSD
    local_train = LOCAL_WORK / "train.jsonl.gz"
    local_val = LOCAL_WORK / "validation.jsonl.gz"
    shutil.copy2(DATA_DIR / "train.jsonl.gz", local_train)
    shutil.copy2(DATA_DIR / "validation.jsonl.gz", local_val)

    train_rows = read_jsonl_gz(local_train)
    val_rows = read_jsonl_gz(local_val)
    log(f"Veri yüklendi: train={len(train_rows):,} | validation={len(val_rows):,}")

    cfg = dict(CONFIG)
    eff_batch = cfg["batch_size"] * cfg["gradient_accumulation"]
    total_steps = int(math.ceil(len(train_rows) * cfg["epochs"] / eff_batch))
    warmup_steps = max(50, int(total_steps * cfg["warmup_ratio"]))
    cfg["steps"] = total_steps
    cfg["warmup_steps"] = warmup_steps
    log(f"Plan: {cfg['epochs']} epoch -> {total_steps:,} adım (eff_batch={eff_batch}, warmup={warmup_steps}, lr={cfg['learning_rate']})")

    random.seed(cfg["seed"])
    np.random.seed(cfg["seed"])
    torch.manual_seed(cfg["seed"])

    tokenizer = AutoTokenizer.from_pretrained(cfg["base_name"])
    model = AutoModelForSeq2SeqLM.from_pretrained(cfg["base_name"], dtype=torch.bfloat16)

    latest_dir = CKPT_DIR / "latest"
    resuming = (latest_dir / "state.json").exists() and (latest_dir / "adapter_config.json").exists()
    state = {"step": 0, "best_loss": 1e10, "best_step": 0, "bad_evaluations": 0, "elapsed_seconds": 0.0, "examples_processed": 0}

    if resuming:
        state = json.loads((latest_dir / "state.json").read_text(encoding="utf-8"))
        log(f"Kaldığı yerden devam ediliyor: adım {state['step']}/{total_steps}, best_loss={state['best_loss']:.5f}")
        model = PeftModel.from_pretrained(model, latest_dir, is_trainable=True)
    else:
        lora_cfg = LoraConfig(
            task_type=TaskType.SEQ_2_SEQ_LM,
            r=cfg["rank"],
            lora_alpha=cfg["lora_alpha"],
            lora_dropout=cfg["lora_dropout"],
            target_modules=cfg["target_modules"],
        )
        model = get_peft_model(model, lora_cfg)
        HIST_FILE.write_text("", encoding="utf-8")

    model.to("cuda")
    model.config.use_cache = False
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    total_p = sum(p.numel() for p in model.parameters())
    log(f"Parametreler: toplam={total_p:,} | eğitilebilir={trainable:,} ({100*trainable/total_p:.2f}%)")

    trainable_params = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(
        trainable_params,
        lr=cfg["learning_rate"],
        weight_decay=cfg["weight_decay"],
        fused=True,
    )
    if resuming and (latest_dir / "resume.pt").exists():
        saved = torch.load(latest_dir / "resume.pt", map_location="cpu", weights_only=False)
        optimizer.load_state_dict(saved["optimizer"])
        random.setstate(saved["random"])
        np.random.set_state(saved["numpy"])
        torch.set_rng_state(saved["torch"])
        if saved.get("cuda"):
            torch.cuda.set_rng_state_all(saved["cuda"])

    t_tok = time.perf_counter()
    train_enc = [(tokenizer(r["input"]).input_ids, tokenizer(r["target"]).input_ids) for r in train_rows]
    val_enc = [(tokenizer(r["input"]).input_ids, tokenizer(r["target"]).input_ids) for r in val_rows]
    train_lens = [max(len(x), len(y)) for x, y in train_enc]
    # Sort validation by length for blazing fast eval
    val_enc.sort(key=lambda pair: max(len(pair[0]), len(pair[1])))
    log(f"Tokenizasyon tamamlandı ({time.perf_counter() - t_tok:.1f}s)")

    pad_id = tokenizer.pad_token_id

    def collate(pairs):
        max_x = max(len(p[0]) for p in pairs)
        max_y = max(len(p[1]) for p in pairs)
        bs = len(pairs)
        x_ids = torch.full((bs, max_x), pad_id, dtype=torch.long)
        x_mask = torch.zeros((bs, max_x), dtype=torch.long)
        y_ids = torch.full((bs, max_y), -100, dtype=torch.long)
        for i, (inp, tgt) in enumerate(pairs):
            lx, ly = len(inp), len(tgt)
            x_ids[i, :lx] = torch.tensor(inp, dtype=torch.long)
            x_mask[i, :lx] = 1
            y_ids[i, :ly] = torch.tensor(tgt, dtype=torch.long)
        return {
            "input_ids": x_ids.to("cuda", non_blocking=True),
            "attention_mask": x_mask.to("cuda", non_blocking=True),
            "labels": y_ids.to("cuda", non_blocking=True),
        }

    def evaluate():
        model.eval()
        val_loss, val_tokens = 0.0, 0
        eb = cfg["eval_batch_size"]
        with torch.inference_mode():
            for off in range(0, len(val_enc), eb):
                batch = collate(val_enc[off:off + eb])
                n_tok = (batch["labels"] != -100).sum().item()
                loss = model(**batch).loss.float().item()
                val_loss += loss * n_tok
                val_tokens += n_tok
        model.train()
        return val_loss / max(1, val_tokens)

    # Pre-build deterministic epoch batch stream
    batches_per_epoch = len(build_epoch_batches(train_lens, eff_batch, cfg["seed"], 0))
    cached_epoch = -1
    cached_batches = []

    def batch_indices_for_step(step_1based):
        nonlocal cached_epoch, cached_batches
        zero_idx = step_1based - 1
        ep, b_idx = divmod(zero_idx, batches_per_epoch)
        if ep != cached_epoch:
            cached_batches = build_epoch_batches(train_lens, eff_batch, cfg["seed"], ep)
            cached_epoch = ep
        return cached_batches[b_idx]

    start_time = time.perf_counter()
    start_step = int(state["step"])
    prev_elapsed = float(state["elapsed_seconds"])
    running_losses = []
    model.train()

    for step in range(state["step"] + 1, total_steps + 1):
        idxs = batch_indices_for_step(step)
        optimizer.zero_grad(set_to_none=True)
        step_loss = 0.0
        mb = cfg["batch_size"]
        ga = cfg["gradient_accumulation"]
        for m in range(ga):
            sub = [train_enc[i] for i in idxs[m * mb:(m + 1) * mb]]
            out = model(**collate(sub))
            if not torch.isfinite(out.loss):
                raise RuntimeError(f"Sonlu olmayan kayıp adım {step}")
            loss = out.loss / ga
            loss.backward()
            step_loss += loss.detach().float().item()

        torch.nn.utils.clip_grad_norm_(trainable_params, 1.0)
        cur_lr = lr_at(step, total_steps, cfg["learning_rate"], warmup_steps, cfg["min_lr_ratio"])
        for g in optimizer.param_groups:
            g["lr"] = cur_lr
        optimizer.step()

        running_losses.append(step_loss)
        elapsed = prev_elapsed + (time.perf_counter() - start_time)
        state.update(
            step=step,
            examples_processed=step * eff_batch,
            elapsed_seconds=elapsed,
        )

        if step % 50 == 0 or step == 1:
            avg_l = sum(running_losses[-50:]) / len(running_losses[-50:])
            sps = (step - start_step) / max(1e-6, time.perf_counter() - start_time)
            eta_min = (total_steps - step) / max(1e-6, sps) / 60.0
            ep_now = step * eff_batch / len(train_rows)
            log(f"Adım {step:5d}/{total_steps} (ep {ep_now:.2f}) | kayıp={avg_l:.4f} | lr={cur_lr:.2e} | {sps:.2f} adım/s | ETA {eta_min:.1f} dk")

        if step % cfg["eval_every"] == 0 or step == total_steps:
            t_ev = time.perf_counter()
            val_loss = evaluate()
            ev_s = time.perf_counter() - t_ev
            better = val_loss < state["best_loss"]
            if better:
                state["best_loss"] = val_loss
                state["best_step"] = step
                state["bad_evaluations"] = 0
                save_checkpoint(model, None, cfg, state, "best")
            else:
                state["bad_evaluations"] += 1
            save_checkpoint(model, optimizer, cfg, state, "latest")
            rec = {
                "step": step,
                "epoch": round(step * eff_batch / len(train_rows), 4),
                "train_loss": round(sum(running_losses) / max(1, len(running_losses)), 5),
                "validation_loss": round(val_loss, 5),
                "best_loss": round(state["best_loss"], 5),
                "best_step": state["best_step"],
                "lr": cur_lr,
                "elapsed_seconds": round(elapsed, 1),
                "eval_seconds": round(ev_s, 1),
                "better": better,
            }
            with HIST_FILE.open("a", encoding="utf-8") as hf:
                hf.write(json.dumps(rec, ensure_ascii=False) + "\n")
                hf.flush()
            tag_str = "YENİ EN İYİ" if better else f"kötü={state['bad_evaluations']}"
            log(f"DOĞRULAMA adım={step} | val_loss={val_loss:.5f} | best={state['best_loss']:.5f} (@{state['best_step']}) | süre={ev_s:.1f}s | {tag_str}")
            running_losses = []
            if state["bad_evaluations"] >= cfg["patience"]:
                log(f"Erken durdurma tetiklendi (patience={cfg['patience']}).")
                break

    summary = {"status": "completed", "state": state, "config": cfg, "gpu": gpu}
    DONE_FILE.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"EĞİTİM TAMAMLANDI! En iyi adım={state['best_step']}, best_loss={state['best_loss']:.5f}, toplam={state['elapsed_seconds']/60:.1f} dk")


if __name__ == "__main__":
    try:
        run_training()
    except Exception:
        tb = traceback.format_exc()
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        ERR_FILE.write_text(tb, encoding="utf-8")
        log("HATA:\n" + tb)
        raise
'''

EVAL_SCRIPT = r'''"""Evaluate Megazeka v5 best checkpoint on frozen test (1,128) + challenge1..6 (model-only & +dictionary)."""
import gzip
import json
from pathlib import Path
import sys
import time
import zipfile
import torch
from peft import PeftModel
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

DRIVE_DIR = Path("/content/drive/MyDrive/megazeka-v5")
DATA_DIR = DRIVE_DIR / "data"
CKPT_BEST = DRIVE_DIR / "checkpoints/best"
REPORT_DIR = DRIVE_DIR / "reports"
WORK_SRC = Path("/content/megazeka_src")

if WORK_SRC.exists():
    import shutil
    shutil.rmtree(WORK_SRC)
WORK_SRC.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(DATA_DIR / "src_megazeka.zip") as zf:
    zf.extractall(WORK_SRC)
sys.path.insert(0, str(WORK_SRC / "src"))

from megazeka import dictionary, lexicon
from megazeka.inference import guard
from megazeka.metrics import measure
from megazeka.text import normalize

# Point lexicon cache to extracted Drive lexicon if present
lex_path = DATA_DIR / "lexicon.json.gz"
if lex_path.exists():
    lexicon.CACHE = lex_path
assert dictionary.valid("misafir"), "zeyrek doğrulaması başarısız!"

REPORT_DIR.mkdir(parents=True, exist_ok=True)
cfg = json.loads((CKPT_BEST / "training_config.json").read_text(encoding="utf-8"))
tokenizer = AutoTokenizer.from_pretrained(cfg["base_name"])
base = AutoModelForSeq2SeqLM.from_pretrained(cfg["base_name"], dtype=torch.bfloat16)
model = PeftModel.from_pretrained(base, CKPT_BEST).to("cuda").eval()
model.config.use_cache = True
print("Model yüklendi:", CKPT_BEST, "| GPU:", torch.cuda.get_device_name(0), flush=True)


def score_targets(source, targets):
    if not targets:
        return []
    x = tokenizer([source] * len(targets), padding=True, return_tensors="pt").to("cuda")
    labels = tokenizer(list(targets), padding=True, return_tensors="pt").input_ids.to("cuda")
    mask = labels != tokenizer.pad_token_id
    with torch.inference_mode():
        logits = model(**x, labels=labels.masked_fill(~mask, -100)).logits.float()
        logp = torch.log_softmax(logits, dim=-1).gather(-1, labels.unsqueeze(-1)).squeeze(-1)
    return (logp * mask).sum(dim=-1).tolist()


def infer_batch(texts, batch_size=32, use_dict=False):
    outs = []
    for off in range(0, len(texts), batch_size):
        grp = [normalize(t) for t in texts[off:off + batch_size]]
        x = tokenizer(grp, padding=True, return_tensors="pt").to("cuda")
        with torch.inference_mode():
            seqs = model.generate(**x, max_new_tokens=224, num_beams=1, do_sample=False)
        decoded = tokenizer.batch_decode(seqs, skip_special_tokens=True)
        for src, raw, ids in zip(grp, decoded, seqs.tolist()):
            final, _ = guard(src, raw, ids, conservative=True, lexicon_guard=False)
            if use_dict:
                final, _ = dictionary.assist(src, final, score_targets)
            outs.append({"input": src, "raw": raw, "output": final})
    return outs


summary = {"checkpoint": str(CKPT_BEST), "config": cfg, "results": {}}

# 1. Frozen test (1,128 pairs)
with gzip.open(DATA_DIR / "test.jsonl.gz", "rt", encoding="utf-8") as f:
    test_rows = [json.loads(line) for line in f if line.strip()]

for tag, use_dict in (("v5", False), ("v5_dict", True)):
    t0 = time.perf_counter()
    preds = infer_batch([r["input"] for r in test_rows], batch_size=32, use_dict=use_dict)
    elapsed = time.perf_counter() - t0
    obs = [{**r, "output": p["output"], "raw_output": p["raw"]} for r, p in zip(test_rows, preds)]
    met = measure(obs)
    met["seconds"] = round(elapsed, 1)
    summary["results"][f"test_{tag}"] = met
    (REPORT_DIR / f"evaluation-{tag}.json").write_text(
        json.dumps({"metrics": met, "rows": obs}, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"TEST ({tag}): exact={met['exact_match']*100:.2f}% | F1={met['edit_f1']:.4f} | overcorr={met['overcorrection']*100:.2f}% | {elapsed:.1f}s", flush=True)

# 2. Challenge 1..6 (model-only and +dictionary)
for cpath in sorted((DATA_DIR / "challenges").glob("challenge*.jsonl")):
    cname = cpath.stem
    crows = [json.loads(line) for line in cpath.read_text(encoding="utf-8").splitlines() if line.strip()]
    for tag, use_dict in (("v5", False), ("v5_dict", True)):
        t0 = time.perf_counter()
        preds = infer_batch([r["source"] for r in crows], batch_size=32, use_dict=use_dict)
        elapsed = time.perf_counter() - t0
        obs = [{**r, "output": p["output"], "raw_output": p["raw"]} for r, p in zip(crows, preds)]
        cats = {}
        for r in obs:
            e = cats.setdefault(r["category"], {"exact": 0, "total": 0})
            e["total"] += 1
            e["exact"] += int(r["output"] == r["target"])
        clean = [r for r in obs if r["source"] == r["target"]]
        clean_bad = [r for r in clean if r["output"] != r["source"]]
        exact = sum(r["output"] == r["target"] for r in obs)
        failures = [r for r in obs if r["output"] != r["target"]]
        rep = {
            "exact": exact,
            "total": len(obs),
            "exact_match": round(exact / max(1, len(obs)), 4),
            "overcorrection": round(len(clean_bad) / len(clean), 4) if clean else None,
            "clean_changed": len(clean_bad),
            "clean_total": len(clean),
            "categories": cats,
            "seconds": round(elapsed, 1),
        }
        summary["results"][f"{cname}_{tag}"] = rep
        (REPORT_DIR / f"{cname}-{tag}.json").write_text(
            json.dumps({**rep, "failures": failures, "rows": obs}, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"{cname:10s} ({tag:7s}): {exact:2d}/{len(obs)} (%{exact*100/len(obs):5.1f}) | koruma_bozma={len(clean_bad)}/{len(clean)} | {elapsed:.1f}s", flush=True)

(REPORT_DIR / "v5_colab_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print("TÜM ÖLÇÜMLER TAMAMLANDI:", REPORT_DIR / "v5_colab_summary.json", flush=True)
'''


def build_notebook():
    cells = [
        md_cell(
            "# Megazeka v5 — Türkçe Yazım Düzeltici (`google/byt5-base` + LoRA r=64, Colab L4)\n\n"
            "- **Taban model:** `google/byt5-base` (582M, BF16)\n"
            "- **Veri:** v5 büyük + genel Türkçe fonetik + modern koruma veri seti (CC0-1.0 kaynaklar)\n"
            "- **Lisans:** Model ve veri `CC BY-NC-SA 4.0`, kod `MIT`\n"
            "- **Akış:** Hücreler sırayla çalışır; eğitim arka plan iş parçacığında Drive'a log/checkpoint yazar, bitince tüm `test` ve `challenge1..6` ölçümleri otomatik çalışır."
        ),
        code_cell(
            "# 1. GPU ve L4 Doğrulama\n"
            "import torch, subprocess\n"
            "print(subprocess.check_output(['nvidia-smi', '--query-gpu=name,memory.total,driver_version', '--format=csv,noheader'], text=True))\n"
            "assert torch.cuda.is_available(), 'GPU bağlı değil!'\n"
            "gpu_name = torch.cuda.get_device_name(0)\n"
            "print('PyTorch:', torch.__version__, '| GPU:', gpu_name, '| BF16:', torch.cuda.is_bf16_supported())\n"
            "assert torch.cuda.is_bf16_supported(), f'BF16 yok ({gpu_name}) — L4 seçmelisin!'"
        ),
        code_cell(
            "# 2. Google Drive Bağla ve Paket Kontrolü\n"
            "from google.colab import drive\n"
            "drive.mount('/content/drive')\n"
            "from pathlib import Path\n"
            "DRIVE_DIR = Path('/content/drive/MyDrive/megazeka-v5')\n"
            "for rel in ('data/train.jsonl.gz', 'data/validation.jsonl.gz', 'data/test.jsonl.gz', 'data/src_megazeka.zip'):\n"
            "    p = DRIVE_DIR / rel\n"
            "    assert p.exists(), f'Eksik dosya: {p}'\n"
            "    print(f'OK: {rel} ({p.stat().st_size/1e6:.2f} MB)')"
        ),
        code_cell(
            "# 3. Bağımlılıkları Kur (peft, rapidfuzz, zeyrek)\n"
            "!pip -q install -U peft rapidfuzz zeyrek safetensors\n"
            "import peft, transformers, rapidfuzz, zeyrek\n"
            "print('transformers:', transformers.__version__, '| peft:', peft.__version__)"
        ),
        code_cell("%%writefile /content/train_v5.py\n" + TRAIN_SCRIPT),
        code_cell("%%writefile /content/eval_v5.py\n" + EVAL_SCRIPT),
        code_cell(
            "# 6. Eğitimi Arka Planda Başlat (loglar Drive'a yazılır; pipe deadlock yok)\n"
            "import subprocess, time\n"
            "from pathlib import Path\n"
            "stdout_f = open('/content/train_stdout.log', 'w', encoding='utf-8')\n"
            "proc = subprocess.Popen(['python3', '/content/train_v5.py'], stdout=stdout_f, stderr=subprocess.STDOUT)\n"
            "print('Eğitim PID:', proc.pid)\n"
            "# İlk log satırlarını bekle\n"
            "log_p = Path('/content/drive/MyDrive/megazeka-v5/logs/train_log.txt')\n"
            "for _ in range(30):\n"
            "    if proc.poll() is not None:\n"
            "        print('Süreç erken bitti rc=', proc.returncode)\n"
            "        print(Path('/content/train_stdout.log').read_text(encoding='utf-8')[-3000:])\n"
            "        break\n"
            "    if log_p.exists() and log_p.stat().st_size > 0:\n"
            "        break\n"
            "    time.sleep(2)\n"
            "if log_p.exists():\n"
            "    print('\\n'.join(log_p.read_text(encoding='utf-8').splitlines()[-12:]))"
        ),
        code_cell(
            "# 7. Eğitim Bitişini Bekle (BEKLE_DK = 360; canlı durum yazdırır)\n"
            "import time, json\n"
            "from pathlib import Path\n"
            "BEKLE_DK = 360\n"
            "log_p = Path('/content/drive/MyDrive/megazeka-v5/logs/train_log.txt')\n"
            "done_p = Path('/content/drive/MyDrive/megazeka-v5/logs/train_done.json')\n"
            "err_p = Path('/content/drive/MyDrive/megazeka-v5/logs/error.txt')\n"
            "t0 = time.time()\n"
            "last_seen = ''\n"
            "while time.time() - t0 < BEKLE_DK * 60:\n"
            "    if err_p.exists():\n"
            "        raise RuntimeError('Eğitim hatası:\\n' + err_p.read_text(encoding='utf-8'))\n"
            "    if done_p.exists():\n"
            "        print('EĞİTİM TAMAMLANDI:', done_p.read_text(encoding='utf-8'))\n"
            "        break\n"
            "    if 'proc' in globals() and proc.poll() is not None and not done_p.exists():\n"
            "        tail = Path('/content/train_stdout.log').read_text(encoding='utf-8')[-3000:] if Path('/content/train_stdout.log').exists() else ''\n"
            "        raise RuntimeError(f'Eğitim süreci beklenmedik biçimde durdu (rc={proc.returncode}).\\n{tail}')\n"
            "    if log_p.exists():\n"
            "        lines = log_p.read_text(encoding='utf-8').splitlines()\n"
            "        if lines and lines[-1] != last_seen:\n"
            "            last_seen = lines[-1]\n"
            "            print(last_seen, flush=True)\n"
            "    time.sleep(30)\n"
            "else:\n"
            "    raise TimeoutError(f'{BEKLE_DK} dk doldu ama eğitim bitmedi; bu hücreyi yeniden çalıştır.')"
        ),
        code_cell(
            "# 8. Otomatik Ölçüm: Dondurulmuş Test (1,128) + Challenge 1..6 (v5 & v5+sözlük)\n"
            "import subprocess, traceback\n"
            "from pathlib import Path\n"
            "res = subprocess.run(['python3', '/content/eval_v5.py'], text=True, capture_output=True)\n"
            "print(res.stdout)\n"
            "if res.returncode != 0:\n"
            "    Path('/content/drive/MyDrive/megazeka-v5/logs/eval_error.txt').write_text(res.stdout + '\\n---STDERR---\\n' + res.stderr, encoding='utf-8')\n"
            "    raise RuntimeError(res.stderr)"
        ),
    ]

    return {
        "nbformat": 4,
        "nbformat_minor": 0,
        "metadata": {
            "accelerator": "GPU",
            "colab": {
                "gpuType": "L4",
                "provenance": [],
                "machine_shape": "hm",
            },
            "kernelspec": {
                "display_name": "Python 3",
                "name": "python3",
            },
            "language_info": {
                "name": "python",
            },
        },
        "cells": cells,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sync-drive", action="store_true")
    args = parser.parse_args()
    nb = build_notebook()
    payload = json.dumps(nb, ensure_ascii=False, indent=2) + "\n"
    out = ROOT / "colab/megazeka_v5_l4.ipynb"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(payload.encode("utf-8"))
    print("Yazıldı:", out, f"({len(payload)/1024:.1f} KB)")
    if args.sync_drive:
        dst = DRIVE_ROOT / "Colab Notebooks/megazeka_v5_l4.ipynb"
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(payload.encode("utf-8"))
        print("Drive kopyalandı:", dst)


if __name__ == "__main__":
    main()
