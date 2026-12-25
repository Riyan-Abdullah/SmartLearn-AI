# SmartLearn AI — Handwritten Word Recognition Architecture (CRNN)

This document explains how **CRNN (Convolutional Recurrent Neural Network)** reads a handwritten word image from left to right.

## Architecture Diagram

```mermaid
flowchart LR
    A["Word Image (Grayscale, H=64, W=Variable)"] --> B["Preprocessing (EXIF fix, Aspect-Preserving Resize, Right Pad to mult of 4)"]
    B --> C["CNN Backbone (5 Conv Blocks, BN, ReLU, Pooling: H 64->1, W W->W/4)"]
    C --> D["Feature Sequence (T = W/4 time steps, C = 512 channels)"]
    D --> E["2-Layer Bidirectional LSTM (Hidden=256 x 2 = 512)"]
    E --> F["Linear Classifier + Log-Softmax (vocab_size incl. CTC BLANK=0)"]
    F --> G["CTC Loss (Training) / Greedy CTC Decoder (Inference)"]
    G --> H["Recognized Word Text"]
```

## Step-by-Step in Simple Language

1. **Image Preprocessing (`deep_learning/preprocessing.py`):**
   - Converts color images to grayscale (ink contrast matters more than RGB color).
   - Fixes phone photo rotation using EXIF tags.
   - Resizes height to `64 px` while preserving aspect ratio so letters are never stretched.
   - Right-pads width to a multiple of `4` using white (`255`) so padded regions align with the CNN's exact downsampling factor (`width // 4`).
   - Records each word's unpadded `valid_width` so CTC ignores trailing blank padding.
2. **CNN (Convolutional Neural Network):**
   - Acts like the model's "eyes," detecting strokes, curves, loops, and character shapes.
   - Reduces vertical height from `64 → 1` and horizontal width by `4x`.
3. **BiLSTM (Bidirectional LSTM):**
   - Reads the visual slices both **left-to-right** and **right-to-left**.
   - Context helps distinguish messy letters (e.g., deciding whether a squiggle is `u` or `n` based on neighboring letters).
4. **CTC Loss (Connectionist Temporal Classification):**
   - Trains the network **without** needing manual bounding boxes around every single letter.
   - Introduces a special `<BLANK>` token (`index = 0`).
   - During decoding, consecutive repeated tokens are collapsed and `<BLANK>` tokens are removed (e.g., `h - h - <BLANK> - i -> "hi"`).

## Configurable Modules (`deep_learning/`)

- `preprocessing.py` — Grayscale, EXIF fix, aspect-preserving resize & padding
- `decoder.py` — Vocabulary, CTC greedy decoder, `jiwer` CER/WER calculation
- `dataset.py` — IAM `words.txt` parser, writer-independent 70/15/15 splitter, PyTorch `Dataset` & variable-width `collate_fn`
- `model.py` — Configurable `CRNN` PyTorch module
- `train.py` — AdamW, CTCLoss, validation monitoring, early stopping, checkpoint saving
- `evaluate.py` — Untouched test evaluation (CER, WER, Exact Word Accuracy, error examples, length chart)
- `inference.py` — Safe `weights_only=True` loader and `torch.inference_mode()` predictor
