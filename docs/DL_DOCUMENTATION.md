# SmartLearn AI — Phase 4 Deep Learning Documentation

## What Handwritten Word Recognition Is
Handwritten word recognition turns a picture of a single handwritten word (for example, a photo from a student's notebook) into plain computer text. Unlike typed OCR, handwriting varies dramatically across writers, pen strokes, lighting, and paper backgrounds.

## Dataset Source, License & Citation
- **Dataset:** *The IAM-database: an English sentence database for offline handwriting recognition* (`IAM Handwriting Database 3.0`)
- **Zenodo Open-Access Mirror:** https://zenodo.org/records/19003721
- **License:** Creative Commons Attribution–NonCommercial 4.0 International (`CC BY-NC 4.0`)
- **Required Citation:**
  > U. Marti and H. Bunke. *The IAM-database: An English Sentence Database for Off-line Handwriting Recognition.* Int. Journal on Document Analysis and Recognition, Volume 5, pages 39–46, 2002.

## Verified Writer-Independent 70 / 15 / 15 Split (`seed=42`)
| Split | Word Samples | Unique Writers | Notes |
|-------|--------------|----------------|-------|
| **Train** | `66,872` | `460` | Official `forms.txt` writer IDs |
| **Validation** | `18,624` | `99` | Used only for model selection & early stopping |
| **Test (Untouched)** | `10,958` | `98` | Evaluated once after training completed |
| **Total** | `96,454` | `657` | `0` missing files, `0` corrupt PNGs, `2` 0-byte skipped |

## Actual Training Configuration (Google Colab T4 GPU)
- **Device:** `cuda` (trained with `torch 2.14.1+cu130`, Python `3.13.18`)
- **Architecture:** CRNN (`in_channels=1`, `img_height=64`, `cnn_out_channels=512`, `lstm_hidden_size=256`, `lstm_num_layers=2`, `dropout=0.25`, `num_classes=79` = 78 chars + `<BLANK>`)
- **Hyperparameters:** `epochs=10`, `batch_size=32`, `learning_rate=0.001` (`AdamW`), `early_stopping_patience=3`, `seed=42`
- **Training Duration:** `4,721.14` seconds (`~1h 18m 41s`)
- **Best Validation Epoch:** **`9`** (`val_loss=0.5332`, `val_cer=0.1487`, `val_wer=0.3461`, `val_exact_word_accuracy=0.6541`)
- **Trained At (UTC):** `2026-12-25T16:57:00.425682+00:00`

### Epoch History
| Epoch | Train Loss | Val Loss | Val CER | Val WER | Val Exact Word Acc |
|-------|------------|----------|---------|---------|--------------------|
| 1 | 2.1739 | 1.5580 | 0.4996 | 0.7082 | 0.2920 |
| 2 | 0.8176 | 0.8198 | 0.2601 | 0.5004 | 0.4998 |
| 3 | 0.5192 | 0.7315 | 0.2194 | 0.4449 | 0.5554 |
| 4 | 0.4038 | 0.6368 | 0.1960 | 0.4149 | 0.5854 |
| 5 | 0.3428 | 0.6190 | 0.1913 | 0.4120 | 0.5882 |
| 6 | 0.2949 | 0.5881 | 0.1800 | 0.3921 | 0.6082 |
| 7 | 0.2626 | 0.5439 | 0.1602 | 0.3553 | 0.6448 |
| 8 | 0.2359 | 0.5580 | 0.1574 | 0.3441 | 0.6562 |
| **9 (Best)** | **0.2145** | **0.5332** | **0.1487** | **0.3461** | **0.6541** |
| 10 | 0.1967 | 0.5406 | 0.1462 | 0.3281 | 0.6721 |

## Untouched Test Set Evaluation (`10,958` Words, `98` Unseen Writers)
| Metric | Value | Percentage |
|--------|-------|------------|
| **CER (Character Error Rate)** | `0.105` | **`10.50%`** |
| **WER (Word Error Rate)** | `0.2676` | **`26.76%`** |
| **Exact Word Accuracy** | `0.7327` | **`73.27%`** |
| **Test CTC Loss** | `0.3581` | — |

*(Note: CER and WER are edit-distance error rates, NOT ordinary classification accuracy. Lower is better for CER/WER; higher is better for Exact Word Accuracy.)*

### Sample Predictions (from `training_metadata.json`)
- **Correct:** `"This" -> "This"`, `"on" -> "on"`, `"the" -> "the"`, `"former" -> "former"`, `"suggests" -> "suggests"`, `"that" -> "that"`, `"all" -> "all"`, `"is" -> "is"`
- **Incorrect:** `"emphasis" -> "enphasis"`, `"legality" -> "Legatity"`, `"Government" -> "Covernment"`, `"leadership" -> "Leadership"`, `"pro-communists" -> "pro-commuinists"`, `"has" -> "hes"`

## Saved Artifacts (`dl_models/`)
- `handwriting_crnn_best.pth` (`40,271,539` bytes)
- `model_config.json` (`160` bytes)
- `vocabulary.json` (`795` bytes — 78 characters + `<BLANK>` = 79 classes)
- `preprocessing_config.json` (`136` bytes)
- `training_metadata.json` (`4,451` bytes)

## Saved Figures (`reports/dl_figures/`)
- `01_iam_dimensions_and_lengths.png`
- `02_sample_handwritten_words.png`
- `03_character_frequency.png`
- `04_crnn_loss_curves.png`
- `test_accuracy_by_word_length.png`

## Model Limitations
1. Recognizes **single English words** only — not full sentences, paragraphs, or equations.
2. Does **not** evaluate whether a student's answer is academically correct — it only transcribes visible characters.
3. Sensitive to capitalization, rare punctuation, proper nouns (e.g., `"Xieng" -> "kieng"`), and visually ambiguous strokes (`n`/`m`, `G`/`C`, `t`/`l`).
4. Does not apply an external language model / beam search decoder — uses fast greedy CTC decoding.
5. Trained for `10` epochs on IAM 3.0; further training with augmentation and learning-rate scheduling could reduce CER/WER further.
6. Local Django deployment runs inference on CPU (`weights_only=True`, `eval()` mode, `torch.inference_mode()`).
