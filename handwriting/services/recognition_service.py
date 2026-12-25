"""
Django inference service for CRNN handwritten word recognition.

Requirements enforced:
- Lazy-load and cache the trained CRNN model from `dl_models/`.
- Always run inference in `eval()` mode with gradients disabled.
- Use the exact same vocabulary and preprocessing config as training.
- Handle missing/untrained model checkpoints gracefully without faking text.
- Never expose filesystem paths, internal errors, or tracebacks to users.
"""

import json
import logging
from pathlib import Path

from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)

DEFAULT_DL_MODELS_DIR = Path(settings.BASE_DIR) / "dl_models"
UNAVAILABLE_MESSAGE = (
    "Handwriting recognition is currently unavailable. Please try again later."
)

# Process-level lazy cache keyed by resolved model directory
_MODEL_CACHE = {}


def clear_recognition_cache():
    """Clear the cached CRNN artifacts (useful for tests or model reloads)."""
    _MODEL_CACHE.clear()


def _resolve_dir(models_dir=None) -> Path:
    return Path(models_dir) if models_dir is not None else DEFAULT_DL_MODELS_DIR


def get_model_status(models_dir=None) -> dict:
    """Return safe availability status without exposing internal filesystem paths."""
    target = _resolve_dir(models_dir)
    required = [
        target / "handwriting_crnn_best.pth",
        target / "model_config.json",
        target / "vocabulary.json",
        target / "preprocessing_config.json",
    ]
    is_ready = all(p.exists() for p in required)
    version = ""
    if is_ready:
        meta_path = target / "training_metadata.json"
        if meta_path.exists():
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                version = f"CRNN-epoch{meta.get('training', {}).get('best_epoch', '?')}"
            except Exception:
                version = "CRNN"
        else:
            version = "CRNN"

    return {
        "available": is_ready,
        "model_version": version,
        "message": (
            "Handwriting recognition model is loaded and ready."
            if is_ready
            else UNAVAILABLE_MESSAGE
        ),
    }


def load_recognition_model(models_dir=None):
    """
    Lazily load and cache `(model, vocab, prep_cfg, device, model_version)`.

    Returns `None` if model artifacts are missing or fail to load.
    """
    target = _resolve_dir(models_dir).resolve()
    key = str(target)
    if key in _MODEL_CACHE:
        return _MODEL_CACHE[key]

    status = get_model_status(target)
    if not status["available"]:
        logger.warning("Handwriting CRNN model artifacts are not present.")
        return None

    try:
        from deep_learning.inference import load_crnn_artifacts

        model, vocab, prep_cfg, device = load_crnn_artifacts(target, device="cpu")
        bundle = {
            "model": model,
            "vocab": vocab,
            "prep_cfg": prep_cfg,
            "device": device,
            "model_version": status["model_version"],
        }
        _MODEL_CACHE[key] = bundle
        return bundle
    except Exception:
        logger.exception("Failed to load handwriting CRNN model artifacts.")
        return None


def preprocess_uploaded_image(image_source, models_dir=None):
    """Preprocess an uploaded image using the exact training preprocessing config."""
    from deep_learning.preprocessing import DEFAULT_PREPROCESSING_CONFIG, PreprocessingConfig, preprocess_image

    prep_cfg = DEFAULT_PREPROCESSING_CONFIG
    target = _resolve_dir(models_dir)
    prep_path = target / "preprocessing_config.json"
    if prep_path.exists():
        try:
            prep_cfg = PreprocessingConfig.from_dict(
                json.loads(prep_path.read_text(encoding="utf-8"))
            )
        except Exception:
            logger.warning("Falling back to default preprocessing config.")

    return preprocess_image(image_source, config=prep_cfg)


def recognize_word(image_source, models_dir=None) -> dict:
    """
    Run handwritten word recognition on a validated image source.

    Returns a structured dict with:
    - `success` (bool)
    - `recognized_text` (str, only populated on success)
    - `model_version` (str)
    - `error_message` (safe user-facing str on failure)
    """
    bundle = load_recognition_model(models_dir=models_dir)
    if bundle is None:
        return {
            "success": False,
            "recognized_text": "",
            "model_version": "",
            "error_message": UNAVAILABLE_MESSAGE,
        }

    try:
        from deep_learning.inference import predict_word_image

        result = predict_word_image(
            image_source,
            model=bundle["model"],
            vocab=bundle["vocab"],
            prep_cfg=bundle["prep_cfg"],
            device=bundle["device"],
        )
        return {
            "success": True,
            "recognized_text": result["recognized_text"],
            "model_version": bundle["model_version"],
            "error_message": "",
        }
    except Exception:
        logger.exception("Handwriting recognition inference failed.")
        return {
            "success": False,
            "recognized_text": "",
            "model_version": bundle.get("model_version", ""),
            "error_message": UNAVAILABLE_MESSAGE,
        }


def process_submission(submission, models_dir=None):
    """
    Execute recognition for a HandwritingSubmission and persist status transitions:
    PENDING -> PROCESSING -> COMPLETED or FAILED.
    """
    from handwriting.models import HandwritingSubmission

    submission.processing_status = HandwritingSubmission.Status.PROCESSING
    submission.error_message = ""
    submission.save(update_fields=["processing_status", "error_message"])

    result = recognize_word(submission.image.path, models_dir=models_dir)
    submission.processed_at = timezone.now()
    submission.model_version = result.get("model_version", "")

    if result["success"]:
        submission.processing_status = HandwritingSubmission.Status.COMPLETED
        submission.recognized_text = result["recognized_text"]
        submission.error_message = ""
    else:
        submission.processing_status = HandwritingSubmission.Status.FAILED
        submission.recognized_text = ""
        submission.error_message = result.get("error_message") or UNAVAILABLE_MESSAGE

    submission.save(
        update_fields=[
            "processing_status",
            "recognized_text",
            "error_message",
            "model_version",
            "processed_at",
        ]
    )
    return submission
