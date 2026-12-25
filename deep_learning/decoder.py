"""
Character vocabulary, CTC encoding/decoding, and CER/WER evaluation helpers.

Index `0` is ALWAYS reserved for the CTC `<BLANK>` token.
Unknown characters outside the training vocabulary are handled explicitly
(ignored during target encoding with an optional counter for diagnostics).
"""

import json
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Tuple

BLANK_TOKEN = "<BLANK>"
BLANK_IDX = 0


class Vocabulary:
    """Bidirectional mapping between characters and CTC integer indices."""

    def __init__(self, chars: Sequence[str]):
        # Deduplicate while preserving deterministic sorted order
        unique_chars = sorted({ch for ch in chars if ch != BLANK_TOKEN})
        self.idx_to_char: List[str] = [BLANK_TOKEN] + unique_chars
        self.char_to_idx: Dict[str, int] = {
            ch: idx for idx, ch in enumerate(self.idx_to_char)
        }

    def __len__(self) -> int:
        return len(self.idx_to_char)

    @property
    def num_classes(self) -> int:
        return len(self.idx_to_char)

    @classmethod
    def from_texts(cls, texts: Iterable[str]) -> "Vocabulary":
        chars = set()
        for text in texts:
            chars.update(text)
        return cls(sorted(chars))

    def encode(self, text: str) -> Tuple[List[int], List[str]]:
        """
        Encode a transcription string to integer token IDs.

        Returns:
            (encoded_ids, unknown_chars)
        """
        encoded = []
        unknown = []
        for ch in text:
            idx = self.char_to_idx.get(ch)
            if idx is None or idx == BLANK_IDX:
                unknown.append(ch)
            else:
                encoded.append(idx)
        return encoded, unknown

    def decode_indices(self, indices: Sequence[int]) -> str:
        """Convert non-blank token indices directly into text (no repeat collapsing)."""
        return "".join(
            self.idx_to_char[idx]
            for idx in indices
            if 0 < idx < len(self.idx_to_char)
        )

    def ctc_greedy_decode(self, indices: Sequence[int]) -> str:
        """
        Perform standard CTC greedy decoding:
        1. Collapse consecutive duplicate token indices.
        2. Remove all CTC blank tokens (index 0).
        3. Map remaining indices to characters.
        """
        chars = []
        prev_idx = None
        for idx in indices:
            idx_int = int(idx)
            if idx_int != prev_idx and idx_int != BLANK_IDX:
                if 0 < idx_int < len(self.idx_to_char):
                    chars.append(self.idx_to_char[idx_int])
            prev_idx = idx_int
        return "".join(chars)

    def save(self, path: Path) -> None:
        data = {
            "blank_token": BLANK_TOKEN,
            "blank_index": BLANK_IDX,
            "characters": self.idx_to_char[1:],
            "vocab_size": len(self.idx_to_char),
        }
        Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "Vocabulary":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(data["characters"])


def ctc_greedy_decode_batch(log_probs_tbc, vocab: Vocabulary, input_lengths=None) -> List[str]:
    """
    Decode a batch of CRNN log-probability outputs shaped `(T, B, C)`.

    Respects per-sample `input_lengths` so padded trailing frames are never decoded.
    """
    # argmax along class dimension -> (T, B)
    predictions = log_probs_tbc.argmax(dim=-1)
    _, batch_size = predictions.shape
    results: List[str] = []

    for b in range(batch_size):
        seq = predictions[:, b].tolist()
        if input_lengths is not None:
            valid_len = int(input_lengths[b])
            seq = seq[:valid_len]
        results.append(vocab.ctc_greedy_decode(seq))

    return results


def compute_recognition_metrics(references: Sequence[str], hypotheses: Sequence[str]) -> Dict[str, float]:
    """
    Compute Character Error Rate (CER), Word Error Rate (WER), and Exact Word Accuracy.

    Uses `jiwer` for standard edit-distance CER/WER calculation.
    """
    if len(references) != len(hypotheses):
        raise ValueError("References and hypotheses must have equal length.")
    if not references:
        return {"cer": 0.0, "wer": 0.0, "exact_word_accuracy": 0.0}

    import jiwer

    cer_val = float(jiwer.cer(list(references), list(hypotheses)))
    wer_val = float(jiwer.wer(list(references), list(hypotheses)))
    exact_matches = sum(1 for r, h in zip(references, hypotheses) if r == h)
    exact_acc = exact_matches / len(references)

    return {
        "cer": round(cer_val, 4),
        "wer": round(wer_val, 4),
        "exact_word_accuracy": round(exact_acc, 4),
    }
