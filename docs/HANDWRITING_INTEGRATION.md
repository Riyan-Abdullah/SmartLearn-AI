# SmartLearn AI — Handwriting Django Integration Guide

## Overview
The `handwriting` Django app integrates the CRNN inference pipeline cleanly into SmartLearn AI without blocking existing Phase 1–3 features.

## Database Model (`handwriting.HandwritingSubmission`)
- `student` — FK to `accounts.CustomUser` (`role="STUDENT"`)
- `image` — `ImageField` stored with UUID filenames under `media/handwriting_uploads/`
- `recognized_text` — Transcribed output (blank until status is `COMPLETED`)
- `processing_status` — `PENDING`, `PROCESSING`, `COMPLETED`, `FAILED`
- `error_message` — Safe user-facing status message only (never file paths or tracebacks)
- `model_version` — e.g. `CRNN-epoch12`
- `created_at`, `processed_at`

## Routes & Authorization
| Route | Role Access | Purpose |
|-------|-------------|---------|
| `/handwriting/` | Student only | Student submission history + model status banner |
| `/handwriting/upload/` | Student only | Validated upload form + live preview |
| `/handwriting/<id>/` | Owning student OR authorized approved teacher | Submission image + recognized word / status |
| `/handwriting/manage/` | Approved teachers only | Submissions from students assigned via `AcademicRecord` |

Unauthorized cross-student or cross-teacher requests raise **HTTP 403**. Unapproved teachers are redirected to `/approval-pending/`.

## Safe Upload Validation (`handwriting/forms.py`)
- Allowed extensions: `.png`, `.jpg`, `.jpeg`, `.webp`
- Max size: **5 MB**
- Real image verification with Pillow (`Image.open().verify()` + format check)
- Random UUID filenames prevent path traversal and filename collisions.

## Inference Service (`handwriting/services/recognition_service.py`)
- Lazy-loads and caches model artifacts (`weights_only=True`).
- Runs in `model.eval()` with `torch.inference_mode()`.
- Reuses exact `vocabulary.json` and `preprocessing_config.json` from training.
- When `dl_models/` does not yet contain a trained model, gracefully marks submissions `FAILED` with:  
  `"Handwriting recognition is currently unavailable. Please try again later."`
- Never retrains models during web requests and never fabricates recognized words.
