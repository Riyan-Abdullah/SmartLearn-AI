"""
Reusable image preprocessing pipeline for handwritten word recognition (CRNN).

Design decisions:
1. Convert images to grayscale ("L") — handwriting strokes depend on luminance,
   not RGB color noise, cutting input channels and memory by 3x.
2. Apply EXIF orientation correction (`ImageOps.exif_transpose`) so mobile
   photos of handwritten words are never fed sideways or upside down.
3. Preserve aspect ratio by scaling height to a fixed target (`target_height=64`)
   and computing proportional width, clamped cleanly to `[min_width, max_width]`.
4. Round/pad width up to a multiple of `width_multiple=4` matching the CNN's
   exact horizontal downsampling factor so CTC sequence lengths stay exact.
5. Pad on the right with white (`255`) representing paper background rather than
   distorting/stretching characters.
6. Scale pixels to `[0, 1]` and normalize with `(x - mean) / std` (default
   `mean=0.5, std=0.5` -> range `[-1, 1]`, padding value `1.0`).
"""

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Tuple, Union

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError


@dataclass
class PreprocessingConfig:
    target_height: int = 64
    min_width: int = 32
    max_width: int = 512
    width_multiple: int = 4
    mean: float = 0.5
    std: float = 0.5
    pad_value: int = 255

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "PreprocessingConfig":
        valid_keys = {f for f in cls.__dataclass_fields__.keys()}
        return cls(**{k: v for k, v in data.items() if k in valid_keys})


DEFAULT_PREPROCESSING_CONFIG = PreprocessingConfig()


def load_grayscale_image(source: Union[str, Path, Image.Image]) -> Image.Image:
    """Safely open an image source, fix EXIF orientation, and convert to grayscale."""
    try:
        if isinstance(source, Image.Image):
            img = source.copy()
        else:
            with Image.open(source) as opened:
                img = ImageOps.exif_transpose(opened).convert("L")
                return img
        img = ImageOps.exif_transpose(img).convert("L")
        return img
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValueError(f"Unable to read valid image data: {exc}") from exc


def resize_and_pad_image(
    img: Image.Image,
    config: PreprocessingConfig = DEFAULT_PREPROCESSING_CONFIG,
) -> Tuple[np.ndarray, int]:
    """
    Resize a grayscale PIL image preserving aspect ratio, then right-pad width.

    Returns:
        (normalized_array, valid_width)
        - normalized_array has shape `(1, target_height, padded_width)` as float32
        - valid_width is the proportional unpadded word width (for exact CTC lengths)
    """
    orig_w, orig_h = img.size
    if orig_w <= 0 or orig_h <= 0:
        raise ValueError("Image has invalid zero or negative dimensions.")

    scale = config.target_height / float(orig_h)
    scaled_w = max(1, int(round(orig_w * scale)))

    # Clamp extreme aspect ratios safely without distorting normal words
    if scaled_w > config.max_width:
        scaled_w = config.max_width

    resized = img.resize((scaled_w, config.target_height), Image.Resampling.BILINEAR)

    # Ensure padded width is at least min_width and divisible by width_multiple (4)
    target_w = max(config.min_width, scaled_w)
    remainder = target_w % config.width_multiple
    if remainder != 0:
        target_w += config.width_multiple - remainder

    canvas = Image.new("L", (target_w, config.target_height), color=config.pad_value)
    canvas.paste(resized, (0, 0))

    arr = np.asarray(canvas, dtype=np.float32) / 255.0
    arr = (arr - config.mean) / config.std
    arr = np.expand_dims(arr, axis=0)  # (1, H, W)

    # valid_width tracks actual word pixels (at least width_multiple so T >= 1)
    valid_width = max(config.width_multiple, min(scaled_w, target_w))
    return arr, valid_width


def preprocess_image(
    source: Union[str, Path, Image.Image],
    config: PreprocessingConfig = DEFAULT_PREPROCESSING_CONFIG,
) -> Tuple[np.ndarray, int]:
    """Full end-to-end preprocessing returning `(tensor_array (1, H, W), valid_width)`."""
    img = load_grayscale_image(source)
    return resize_and_pad_image(img, config=config)


def compute_ctc_input_length(valid_width: int, width_multiple: int = 4) -> int:
    """Compute exact CNN output time steps from an unpadded resized image width."""
    return max(1, int(valid_width) // int(width_multiple))
