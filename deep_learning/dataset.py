"""
IAM Handwriting Database parser, writer-independent splitter, and PyTorch Dataset.

Expected IAM structure under `data/handwriting/raw/`:
- `words/` directory containing word PNG images (`a01/a01-000u/a01-000u-00-00.png`)
- `words.txt` (or `ascii/words.txt`) containing word-level annotations
- Optional `forms.txt` (or `ascii/forms.txt`) mapping form IDs -> writer IDs
  for strict writer-independent 70 / 15 / 15 splitting.
"""

import csv
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
import torch
from torch.utils.data import Dataset

from .decoder import Vocabulary
from .preprocessing import (
    DEFAULT_PREPROCESSING_CONFIG,
    PreprocessingConfig,
    compute_ctc_input_length,
    preprocess_image,
)


@dataclass
class WordSample:
    word_id: str
    image_path: str
    transcription: str
    writer_id: str
    form_id: str


def _parse_forms_writer_map(forms_txt_path: Path) -> Dict[str, str]:
    """Map IAM `form_id` -> `writer_id` using `forms.txt`."""
    mapping: Dict[str, str] = {}
    if not forms_txt_path or not forms_txt_path.exists():
        return mapping

    for line in forms_txt_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) >= 2:
            mapping[parts[0]] = parts[1]
    return mapping


def locate_iam_files(raw_dir: Path) -> Tuple[Optional[Path], Optional[Path], Optional[Path]]:
    """Locate IAM `words.txt`, `words/` folder, and optional `forms.txt`."""
    raw_dir = Path(raw_dir)
    words_txt_candidates = [raw_dir / "words.txt", raw_dir / "ascii" / "words.txt"]
    forms_txt_candidates = [raw_dir / "forms.txt", raw_dir / "ascii" / "forms.txt"]
    words_dir_candidates = [raw_dir / "words"]

    words_txt = next((p for p in words_txt_candidates if p.exists()), None)
    forms_txt = next((p for p in forms_txt_candidates if p.exists()), None)
    words_dir = next((p for p in words_dir_candidates if p.is_dir()), None)
    return words_txt, words_dir, forms_txt


def parse_iam_words(raw_dir: Path, skip_err: bool = True) -> Tuple[List[WordSample], Dict[str, int]]:
    """
    Parse IAM word-level annotations into validated `WordSample` entries.

    Returns:
        (samples, diagnostics_dict)
    """
    words_txt, words_dir, forms_txt = locate_iam_files(raw_dir)
    if words_txt is None or words_dir is None:
        raise FileNotFoundError(
            "IAM Handwriting Database files not found under data/handwriting/raw/. "
            "Expected `words.txt` (or `ascii/words.txt`) and `words/` directory."
        )

    writer_map = _parse_forms_writer_map(forms_txt) if forms_txt else {}
    samples: List[WordSample] = []
    stats = {
        "total_annotation_lines": 0,
        "skipped_err_status": 0,
        "skipped_missing_file": 0,
        "skipped_empty_file": 0,
        "skipped_empty_label": 0,
        "valid_samples": 0,
    }

    for raw_line in words_txt.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        stats["total_annotation_lines"] += 1
        parts = line.split(" ")
        if len(parts) < 9:
            continue

        word_id = parts[0]
        status = parts[1]
        if skip_err and status != "ok":
            stats["skipped_err_status"] += 1
            continue

        transcription = " ".join(parts[8:]).strip()
        if not transcription:
            stats["skipped_empty_label"] += 1
            continue

        # IAM word_id example: a01-000u-00-00 -> path: words/a01/a01-000u/a01-000u-00-00.png
        id_parts = word_id.split("-")
        if len(id_parts) < 2:
            stats["skipped_missing_file"] += 1
            continue

        top_dir = id_parts[0]
        form_id = f"{id_parts[0]}-{id_parts[1]}"
        img_path = words_dir / top_dir / form_id / f"{word_id}.png"

        if not img_path.exists():
            stats["skipped_missing_file"] += 1
            continue
        if img_path.stat().st_size == 0:
            stats["skipped_empty_file"] += 1
            continue

        # Use official writer ID from forms.txt when present; otherwise fall back to form_id
        writer_id = writer_map.get(form_id, f"form_{form_id}")
        samples.append(
            WordSample(
                word_id=word_id,
                image_path=str(img_path),
                transcription=transcription,
                writer_id=writer_id,
                form_id=form_id,
            )
        )

    stats["valid_samples"] = len(samples)
    return samples, stats


def create_writer_independent_splits(
    samples: Sequence[WordSample],
    train_ratio: float = 0.70,
    val_ratio: float = 0.15,
    test_ratio: float = 0.15,
    seed: int = 42,
    splits_dir: Optional[Path] = None,
) -> Tuple[List[WordSample], List[WordSample], List[WordSample]]:
    """
    Split samples strictly by `writer_id` so no writer appears in more than one split.
    Verifies zero writer overlap and zero duplicate image paths across splits.
    """
    if abs((train_ratio + val_ratio + test_ratio) - 1.0) > 1e-6:
        raise ValueError("Split ratios must sum to 1.0.")

    by_writer: Dict[str, List[WordSample]] = {}
    for s in samples:
        by_writer.setdefault(s.writer_id, []).append(s)

    writers = sorted(by_writer.keys())
    rng = random.Random(seed)
    rng.shuffle(writers)

    n_writers = len(writers)
    n_train = max(1, int(round(n_writers * train_ratio)))
    n_val = max(1, int(round(n_writers * val_ratio)))
    if n_train + n_val >= n_writers:
        n_val = max(1, n_writers - n_train - 1)

    train_writers = set(writers[:n_train])
    val_writers = set(writers[n_train : n_train + n_val])
    test_writers = set(writers[n_train + n_val :])

    train_samples = [s for w in train_writers for s in by_writer[w]]
    val_samples = [s for w in val_writers for s in by_writer[w]]
    test_samples = [s for w in test_writers for s in by_writer[w]]

    # Strict leakage assertions
    assert train_writers.isdisjoint(val_writers), "Writer leakage: train/val overlap!"
    assert train_writers.isdisjoint(test_writers), "Writer leakage: train/test overlap!"
    assert val_writers.isdisjoint(test_writers), "Writer leakage: val/test overlap!"

    train_paths = {s.image_path for s in train_samples}
    val_paths = {s.image_path for s in val_samples}
    test_paths = {s.image_path for s in test_samples}
    assert train_paths.isdisjoint(val_paths)
    assert train_paths.isdisjoint(test_paths)
    assert val_paths.isdisjoint(test_paths)

    if splits_dir is not None:
        splits_dir = Path(splits_dir)
        splits_dir.mkdir(parents=True, exist_ok=True)
        for name, subset in [("train", train_samples), ("val", val_samples), ("test", test_samples)]:
            manifest = splits_dir / f"{name}.csv"
            with manifest.open("w", newline="", encoding="utf-8") as fh:
                writer = csv.writer(fh)
                writer.writerow(["word_id", "image_path", "transcription", "writer_id", "form_id"])
                for item in subset:
                    writer.writerow([
                        item.word_id, item.image_path, item.transcription, item.writer_id, item.form_id
                    ])

    return train_samples, val_samples, test_samples


def load_split_manifest(manifest_path: Path) -> List[WordSample]:
    """Load a previously saved CSV split manifest."""
    samples: List[WordSample] = []
    with Path(manifest_path).open("r", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            samples.append(
                WordSample(
                    word_id=row["word_id"],
                    image_path=row["image_path"],
                    transcription=row["transcription"],
                    writer_id=row["writer_id"],
                    form_id=row["form_id"],
                )
            )
    return samples


class HandwritingWordDataset(Dataset):
    """PyTorch Dataset yielding preprocessed variable-width grayscale word tensors."""

    def __init__(
        self,
        samples: Sequence[WordSample],
        vocab: Vocabulary,
        config: PreprocessingConfig = DEFAULT_PREPROCESSING_CONFIG,
    ):
        self.samples = list(samples)
        self.vocab = vocab
        self.config = config

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, index: int):
        sample = self.samples[index]
        arr, valid_width = preprocess_image(sample.image_path, config=self.config)
        encoded, _ = self.vocab.encode(sample.transcription)
        input_length = compute_ctc_input_length(valid_width, self.config.width_multiple)
        # Ensure CTC constraint input_length >= target_length whenever possible
        return (
            torch.from_numpy(arr),
            torch.tensor(encoded, dtype=torch.long),
            input_length,
            len(encoded),
            sample.transcription,
        )


def crnn_collate_fn(batch):
    """
    Pad variable-width images on the right to the batch max width (multiple of 4),
    while preserving exact unpadded `input_lengths` for CTCLoss and CTC decoding.
    """
    images, targets, input_lengths, target_lengths, texts = zip(*batch)
    max_width = max(img.shape[2] for img in images)
    if max_width % 4 != 0:
        max_width += 4 - (max_width % 4)
    height = images[0].shape[1]

    # Normalized white paper background value = (1.0 - 0.5) / 0.5 = 1.0
    padded_images = torch.ones((len(images), 1, height, max_width), dtype=torch.float32)
    for i, img in enumerate(images):
        padded_images[i, :, :, : img.shape[2]] = img

    flat_targets = torch.cat(targets, dim=0)
    input_lengths_tensor = torch.tensor(input_lengths, dtype=torch.long)
    target_lengths_tensor = torch.tensor(target_lengths, dtype=torch.long)

    return padded_images, flat_targets, input_lengths_tensor, target_lengths_tensor, list(texts)
