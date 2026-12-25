"""Standalone PyTorch inference helper for the trained CRNN model."""

import json
from pathlib import Path
from typing import Dict, Union

import torch
from PIL import Image

from .decoder import Vocabulary, ctc_greedy_decode_batch
from .model import CRNN, CRNNConfig
from .preprocessing import PreprocessingConfig, compute_ctc_input_length, preprocess_image


def load_crnn_artifacts(models_dir: Path, device: str = "cpu"):
    """Load saved CRNN checkpoint safely with `weights_only=True`."""
    models_dir = Path(models_dir)
    ckpt_path = models_dir / "handwriting_crnn_best.pth"
    model_cfg_path = models_dir / "model_config.json"
    vocab_path = models_dir / "vocabulary.json"
    prep_cfg_path = models_dir / "preprocessing_config.json"

    for p in (ckpt_path, model_cfg_path, vocab_path, prep_cfg_path):
        if not p.exists():
            raise FileNotFoundError("Required handwriting model artifact is missing.")

    vocab = Vocabulary.load(vocab_path)
    model_cfg = CRNNConfig.from_dict(json.loads(model_cfg_path.read_text(encoding="utf-8")))
    prep_cfg = PreprocessingConfig.from_dict(json.loads(prep_cfg_path.read_text(encoding="utf-8")))

    torch_device = torch.device(device)
    model = CRNN(model_cfg).to(torch_device)
    state_dict = torch.load(ckpt_path, map_location=torch_device, weights_only=True)
    model.load_state_dict(state_dict)
    model.eval()
    return model, vocab, prep_cfg, torch_device


def predict_word_image(
    source: Union[str, Path, Image.Image],
    model: CRNN,
    vocab: Vocabulary,
    prep_cfg: PreprocessingConfig,
    device: torch.device,
) -> Dict:
    """Run single-word CRNN inference in eval mode with gradients disabled."""
    arr, valid_width = preprocess_image(source, config=prep_cfg)
    tensor = torch.from_numpy(arr).unsqueeze(0).to(device)  # (1, 1, H, W)
    input_len = compute_ctc_input_length(valid_width, prep_cfg.width_multiple)

    model.eval()
    with torch.inference_mode():
        log_probs = model(tensor)
        t_max = log_probs.size(0)
        eff_len = min(input_len, t_max)
        decoded = ctc_greedy_decode_batch(log_probs.cpu(), vocab, [eff_len])[0]

    return {"recognized_text": decoded, "time_steps": eff_len}
