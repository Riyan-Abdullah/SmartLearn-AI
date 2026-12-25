"""
Evaluate the saved best CRNN checkpoint on the untouched test split.

Computes:
- Character Error Rate (CER)
- Word Error Rate (WER)
- Exact Word Accuracy
- Test CTC Loss
- Sample correct/incorrect predictions & error analysis by word length
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

from .dataset import HandwritingWordDataset, crnn_collate_fn, load_split_manifest
from .decoder import BLANK_IDX, Vocabulary
from .model import CRNN, CRNNConfig
from .preprocessing import PreprocessingConfig
from .train import _evaluate_loader


def evaluate_saved_model(
    splits_dir: Path = Path("data/handwriting/splits"),
    models_dir: Path = Path("dl_models"),
    figures_dir: Path = Path("reports/dl_figures"),
    batch_size: int = 32,
):
    splits_dir = Path(splits_dir)
    models_dir = Path(models_dir)
    figures_dir = Path(figures_dir)
    figures_dir.mkdir(parents=True, exist_ok=True)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    test_manifest = splits_dir / "test.csv"
    ckpt_path = models_dir / "handwriting_crnn_best.pth"
    if not test_manifest.exists():
        raise FileNotFoundError(f"Missing test split manifest: {test_manifest}")
    if not ckpt_path.exists():
        raise FileNotFoundError(f"Missing trained checkpoint: {ckpt_path}")

    vocab = Vocabulary.load(models_dir / "vocabulary.json")
    model_cfg = CRNNConfig.from_dict(json.loads((models_dir / "model_config.json").read_text(encoding="utf-8")))
    prep_cfg = PreprocessingConfig.from_dict(
        json.loads((models_dir / "preprocessing_config.json").read_text(encoding="utf-8"))
    )

    test_samples = load_split_manifest(test_manifest)
    test_ds = HandwritingWordDataset(test_samples, vocab, prep_cfg)
    test_loader = DataLoader(
        test_ds, batch_size=batch_size, shuffle=False, collate_fn=crnn_collate_fn, num_workers=0
    )

    model = CRNN(model_cfg).to(device)
    model.load_state_dict(torch.load(ckpt_path, map_location=device, weights_only=True))
    criterion = nn.CTCLoss(blank=BLANK_IDX, zero_infinity=True)

    metrics, refs, hyps = _evaluate_loader(model, test_loader, criterion, vocab, device)

    correct_examples = [(r, h) for r, h in zip(refs, hyps) if r == h][:10]
    incorrect_examples = [(r, h) for r, h in zip(refs, hyps) if r != h][:15]

    # Exact word accuracy grouped by word length
    by_len = defaultdict(lambda: [0, 0])
    for r, h in zip(refs, hyps):
        bucket = min(len(r), 10)  # 10 means 10+ chars
        by_len[bucket][1] += 1
        if r == h:
            by_len[bucket][0] += 1

    # Save accuracy-by-length chart
    lengths = sorted(by_len.keys())
    accs = [by_len[k][0] / by_len[k][1] * 100.0 for k in lengths]
    labels = [f"{k}+" if k == 10 else str(k) for k in lengths]
    plt.figure(figsize=(8, 4.5))
    plt.bar(labels, accs, color="#1E3A5F")
    plt.xlabel("Ground-Truth Word Length (characters)")
    plt.ylabel("Exact Word Accuracy (%)")
    plt.title("Test Exact Word Accuracy by Word Length")
    plt.ylim(0, 100)
    plt.tight_layout()
    plt.savefig(figures_dir / "test_accuracy_by_word_length.png", dpi=150, bbox_inches="tight")
    plt.close()

    # Persist test metrics cleanly into training_metadata.json
    meta_path = models_dir / "training_metadata.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        meta["test_metrics"] = metrics
        meta["sample_correct_predictions"] = correct_examples
        meta["sample_incorrect_predictions"] = incorrect_examples
        meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")

    print("Test Evaluation Metrics:", json.dumps(metrics, indent=2))
    return metrics, correct_examples, incorrect_examples


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--splits-dir", type=Path, default=Path("data/handwriting/splits"))
    parser.add_argument("--models-dir", type=Path, default=Path("dl_models"))
    parser.add_argument("--figures-dir", type=Path, default=Path("reports/dl_figures"))
    parser.add_argument("--batch-size", type=int, default=32)
    args = parser.parse_args()
    evaluate_saved_model(args.splits_dir, args.models_dir, args.figures_dir, args.batch_size)
