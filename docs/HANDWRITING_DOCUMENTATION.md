# SmartLearn AI — Phase 4 Deep Learning Documentation

## What Handwritten Word Recognition Is
Handwritten word recognition turns a picture of a single handwritten word (for example, a photo from a student's notebook) into plain computer text. Unlike typed OCR, handwriting varies dramatically between writers, pen strokes, lighting, and paper backgrounds.

## How We Evaluate Recognition Quality
We **never** treat CER or WER as ordinary classification accuracy:
- **CER (Character Error Rate):** Edit distance at the character level divided by total true characters. Lower is better (`0.00` = perfect).
- **WER (Word Error Rate):** Edit distance at the word level divided by total words. Lower is better.
- **Exact Word Accuracy:** Percentage of complete words recognized with zero character errors (`0%–100%`). Higher is better.

## Data Splitting & Writer-Independent Rule
- Split ratios: **70% Training / 15% Validation / 15% Test**.
- Splits are **writer-independent** (using IAM `forms.txt` writer IDs when present; falling back to `form_id` if absent). The same writer never appears in more than one split, preventing optimistic leakage.
- Split manifests are saved under `data/handwriting/splits/` (`train.csv`, `val.csv`, `test.csv`).

## Current Training & Evaluation Status
- **Pipeline, model, scripts, notebooks, Django app, UI, and tests:** Implemented and verified.
- **IAM dataset download, model training, and test evaluation:** **Pending** user-supplied IAM dataset (requires manual registration on the official FKI portal). No fabricated accuracy numbers or dummy checkpoints are reported.

## Model Limitations
1. Recognizes **single words**, not full paragraphs or equations.
2. Does **not** evaluate whether an answer is academically correct — it only transcribes visible characters.
3. Accuracy depends on image clarity, lighting, cropping, and writer similarity to training data.
4. CPU training on full IAM (~90k+ word images) takes significantly longer than GPU training; CUDA is automatically used when available.

## Reproducing Training & Evaluation
Once IAM is placed in `data/handwriting/raw/`:
```powershell
.\venv\Scripts\Activate.ps1
python -m deep_learning.train --epochs 25 --batch-size 32 --lr 0.001
python -m deep_learning.evaluate
```
Saved artifacts will appear under `dl_models/`:
- `handwriting_crnn_best.pth`
- `model_config.json`
- `vocabulary.json`
- `preprocessing_config.json`
- `training_metadata.json`
