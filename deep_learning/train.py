"""
Training script for SmartLearn AI CRNN handwritten word recognition model.

Usage (after placing legally obtained IAM dataset under data/handwriting/raw/):
    python -m deep_learning.train --epochs 25 --batch-size 32 --lr 0.001

Supports CPU and CUDA automatically, early stopping on validation loss,
best-checkpoint saving, and honest refusal if real training data is absent.
"""

import argparse
import json
import random
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from tqdm import tqdm

from .dataset import (
    HandwritingWordDataset,
    create_writer_independent_splits,
    crnn_collate_fn,
    load_split_manifest,
    parse_iam_words,
)
from .decoder import BLANK_IDX, Vocabulary, compute_recognition_metrics, ctc_greedy_decode_batch
from .model import CRNN, CRNNConfig
from .preprocessing import DEFAULT_PREPROCESSING_CONFIG, PreprocessingConfig


def set_seed(seed: int = 42):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def _evaluate_loader(model, loader, criterion, vocab, device):
    model.eval()
    total_loss = 0.0
    total_batches = 0
    refs: List[str] = []
    hyps: List[str] = []

    with torch.inference_mode():
        for images, targets, input_lengths, target_lengths, texts in loader:
            images = images.to(device)
            targets = targets.to(device)
            log_probs = model(images)
            t_max = log_probs.size(0)
            clamped_input_lengths = torch.clamp(input_lengths, min=1, max=t_max)

            loss = criterion(log_probs, targets, clamped_input_lengths, target_lengths)
            if torch.isfinite(loss):
                total_loss += float(loss.item())
                total_batches += 1

            preds = ctc_greedy_decode_batch(log_probs.cpu(), vocab, clamped_input_lengths)
            refs.extend(texts)
            hyps.extend(preds)

    avg_loss = total_loss / max(1, total_batches)
    metrics = compute_recognition_metrics(refs, hyps)
    metrics["loss"] = round(avg_loss, 4)
    return metrics, refs, hyps


def _select_writer_subset(samples, target_count: int, seed: int = 42):
    """Select approximately `target_count` samples grouped by whole writers."""
    if target_count <= 0 or target_count >= len(samples):
        return list(samples)
    by_writer = {}
    for s in samples:
        by_writer.setdefault(s.writer_id, []).append(s)
    writers = sorted(by_writer.keys())
    rng = random.Random(seed)
    rng.shuffle(writers)

    chosen = []
    for w in writers:
        chosen.extend(by_writer[w])
        if len(chosen) >= target_count:
            break
    return chosen


def train_crnn(
    raw_dir: Path,
    splits_dir: Path,
    models_dir: Path,
    epochs: int = 25,
    batch_size: int = 32,
    lr: float = 1e-3,
    patience: int = 5,
    seed: int = 42,
    max_samples: int = 0,
    use_existing_splits: bool = False,
    max_train_samples: int = 0,
    max_val_samples: int = 0,
    preprocessing_config: PreprocessingConfig = DEFAULT_PREPROCESSING_CONFIG,
) -> Dict:
    """Train CRNN end-to-end on real IAM word images and save best artifacts."""
    set_seed(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    splits_dir = Path(splits_dir)
    if use_existing_splits:
        train_manifest = splits_dir / "train.csv"
        val_manifest = splits_dir / "val.csv"
        test_manifest = splits_dir / "test.csv"
        if not (train_manifest.exists() and val_manifest.exists()):
            raise FileNotFoundError(
                f"Existing split manifests not found in {splits_dir}."
            )
        full_train = load_split_manifest(train_manifest)
        full_val = load_split_manifest(val_manifest)
        full_test_count = len(load_split_manifest(test_manifest)) if test_manifest.exists() else 0

        train_s = _select_writer_subset(full_train, max_train_samples, seed=seed)
        val_s = _select_writer_subset(full_val, max_val_samples, seed=seed)
        stats = {
            "source": "existing_manifests",
            "full_train_available": len(full_train),
            "full_val_available": len(full_val),
            "full_test_untouched": full_test_count,
        }
        test_count_reported = full_test_count
        print(
            f"Using existing splits | train={len(train_s)} ({len({s.writer_id for s in train_s})} writers) | "
            f"val={len(val_s)} ({len({s.writer_id for s in val_s})} writers) | "
            f"untouched test={full_test_count}"
        )
    else:
        samples, stats = parse_iam_words(raw_dir)
        if max_samples > 0:
            samples = samples[:max_samples]
        if len(samples) < 10:
            raise RuntimeError(
                f"Not enough real word images to train (found {len(samples)})."
            )

        train_s, val_s, test_s = create_writer_independent_splits(
            samples, seed=seed, splits_dir=splits_dir
        )
        test_count_reported = len(test_s)

    # Build character vocabulary strictly from TRAINING transcriptions
    vocab = Vocabulary.from_texts(s.transcription for s in train_s)

    train_ds = HandwritingWordDataset(train_s, vocab, preprocessing_config)
    val_ds = HandwritingWordDataset(val_s, vocab, preprocessing_config)

    train_loader = DataLoader(
        train_ds, batch_size=batch_size, shuffle=True, collate_fn=crnn_collate_fn, num_workers=0
    )
    val_loader = DataLoader(
        val_ds, batch_size=batch_size, shuffle=False, collate_fn=crnn_collate_fn, num_workers=0
    )

    model_cfg = CRNNConfig(
        in_channels=1,
        img_height=preprocessing_config.target_height,
        num_classes=vocab.num_classes,
    )
    model = CRNN(model_cfg).to(device)
    criterion = nn.CTCLoss(blank=BLANK_IDX, zero_infinity=True)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)

    models_dir = Path(models_dir)
    models_dir.mkdir(parents=True, exist_ok=True)
    ckpt_path = models_dir / "handwriting_crnn_best.pth"

    history = []
    best_val_loss = float("inf")
    best_epoch = 0
    best_val_metrics = {}
    epochs_no_improve = 0
    start_time = time.time()

    for epoch in range(1, epochs + 1):
        model.train()
        running_loss = 0.0
        batches = 0

        for images, targets, input_lengths, target_lengths, _ in tqdm(
            train_loader, desc=f"Epoch {epoch}/{epochs}", leave=False
        ):
            images = images.to(device)
            targets = targets.to(device)
            optimizer.zero_grad()

            log_probs = model(images)
            t_max = log_probs.size(0)
            clamped_input_lengths = torch.clamp(input_lengths, min=1, max=t_max)

            loss = criterion(log_probs, targets, clamped_input_lengths, target_lengths)
            if not torch.isfinite(loss):
                continue

            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=5.0)
            optimizer.step()

            running_loss += float(loss.item())
            batches += 1

        train_loss = round(running_loss / max(1, batches), 4)
        val_metrics, _, _ = _evaluate_loader(model, val_loader, criterion, vocab, device)

        record = {
            "epoch": epoch,
            "train_loss": train_loss,
            "val_loss": val_metrics["loss"],
            "val_cer": val_metrics["cer"],
            "val_wer": val_metrics["wer"],
            "val_exact_word_accuracy": val_metrics["exact_word_accuracy"],
        }
        history.append(record)
        print(
            f"Epoch {epoch:02d} | train_loss={train_loss:.4f} | "
            f"val_loss={val_metrics['loss']:.4f} | val_cer={val_metrics['cer']:.4f}"
        )

        if val_metrics["loss"] < best_val_loss:
            best_val_loss = val_metrics["loss"]
            best_epoch = epoch
            best_val_metrics = val_metrics
            epochs_no_improve = 0
            torch.save(model.state_dict(), ckpt_path)
        else:
            epochs_no_improve += 1
            if epochs_no_improve >= patience:
                print(f"Early stopping triggered at epoch {epoch}.")
                break

    duration_sec = round(time.time() - start_time, 2)

    # Save reproducible configs & metadata (test set intentionally untouched here!)
    vocab.save(models_dir / "vocabulary.json")
    (models_dir / "model_config.json").write_text(
        json.dumps(model_cfg.to_dict(), indent=2), encoding="utf-8"
    )
    (models_dir / "preprocessing_config.json").write_text(
        json.dumps(preprocessing_config.to_dict(), indent=2), encoding="utf-8"
    )

    metadata = {
        "project": "SmartLearn AI",
        "phase": "Phase 4 — Handwritten Word Recognition (CRNN)",
        "dataset": {
            "name": "IAM Handwriting Database (Word-level)",
            "source_url": "https://fki.tic.heia-fr.ch/databases/iam-handwriting-database",
            "annotation_stats": stats,
            "train_samples": len(train_s),
            "train_writers": len({s.writer_id for s in train_s}),
            "val_samples": len(val_s),
            "val_writers": len({s.writer_id for s in val_s}),
            "test_samples": test_count_reported,
            "writer_independent_split": True,
            "used_existing_splits": use_existing_splits,
            "max_train_samples_arg": max_train_samples,
            "max_val_samples_arg": max_val_samples,
        },
        "training": {
            "device": str(device),
            "epochs_configured": epochs,
            "epochs_completed": len(history),
            "best_epoch": best_epoch,
            "batch_size": batch_size,
            "learning_rate": lr,
            "early_stopping_patience": patience,
            "seed": seed,
            "duration_seconds": duration_sec,
            "best_validation_metrics": best_val_metrics,
            "history": history,
        },
        "test_metrics": None,  # Populated strictly by evaluate.py on untouched test set
        "python_version": __import__("sys").version,
        "torch_version": torch.__version__,
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    (models_dir / "training_metadata.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )
    return metadata


def main():
    parser = argparse.ArgumentParser(description="Train SmartLearn AI CRNN model.")
    parser.add_argument("--raw-dir", type=Path, default=Path("data/handwriting/raw"))
    parser.add_argument("--splits-dir", type=Path, default=Path("data/handwriting/splits"))
    parser.add_argument("--models-dir", type=Path, default=Path("dl_models"))
    parser.add_argument("--epochs", type=int, default=25)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--patience", type=int, default=5)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-samples", type=int, default=0, help="Optional cap for quick smoke tests.")
    parser.add_argument("--use-existing-splits", action="store_true", help="Load existing split manifests without modifying them.")
    parser.add_argument("--max-train-samples", type=int, default=0, help="Optional writer-grouped subset size from train.csv.")
    parser.add_argument("--max-val-samples", type=int, default=0, help="Optional writer-grouped subset size from val.csv.")
    args = parser.parse_args()

    train_crnn(
        raw_dir=args.raw_dir,
        splits_dir=args.splits_dir,
        models_dir=args.models_dir,
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        patience=args.patience,
        seed=args.seed,
        max_samples=args.max_samples,
        use_existing_splits=args.use_existing_splits,
        max_train_samples=args.max_train_samples,
        max_val_samples=args.max_val_samples,
    )


if __name__ == "__main__":
    main()
