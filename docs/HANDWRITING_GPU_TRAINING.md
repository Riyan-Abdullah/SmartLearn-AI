# SmartLearn AI — GPU Training Guide (Google Colab / Kaggle)

Training the full `H=64`, `512`-channel **CRNN** on IAM 3.0 (`66,872` train words) is **~20–40× faster** on a free T4 GPU than on an 8-core laptop CPU (~15–30 minutes instead of ~60 hours).

We prepared a **self-contained notebook** that embeds our exact local `deep_learning/` code verbatim and downloads IAM 3.0 directly from Zenodo (with MD5 verification):

- [`notebooks/SmartLearn_AI_CRNN_GPU_Colab.ipynb`](../notebooks/SmartLearn_AI_CRNN_GPU_Colab.ipynb)

---

## Step-by-Step (Google Colab — Recommended)

1. Open [https://colab.research.google.com/](https://colab.research.google.com/).
2. Click **Upload** → select `notebooks/SmartLearn_AI_CRNN_GPU_Colab.ipynb` from your project folder.
3. Click **Runtime → Change runtime type → T4 GPU → Save**.
4. Click **Runtime → Run all** (takes roughly **15–30 minutes** total).
5. At the end, your browser automatically downloads **`smartlearn_dl_models.zip`** containing:
   - `dl_models/handwriting_crnn_best.pth`
   - `dl_models/model_config.json`
   - `dl_models/vocabulary.json`
   - `dl_models/preprocessing_config.json`
   - `dl_models/training_metadata.json`
   - `reports/dl_figures/04_crnn_loss_curves.png`
   - `reports/dl_figures/test_accuracy_by_word_length.png`
6. Extract `smartlearn_dl_models.zip` straight into your project root:
   `C:\Users\DELL\OneDrive\Desktop\SmartLearn_AI\`
7. Tell me it's extracted! I will immediately:
   - Verify the saved artifacts and exact real metrics from `training_metadata.json`.
   - Test actual handwritten word image inference through Django's `handwriting/services/recognition_service.py`.
   - Verify the student upload & recognition result workflow end-to-end.
   - Update `docs/DL_DOCUMENTATION.md` and deliver the final Phase 4 report!

---

## Alternative: Kaggle Notebook

1. Create a new notebook on [https://www.kaggle.com/code](https://www.kaggle.com/code).
2. Import `notebooks/SmartLearn_AI_CRNN_GPU_Colab.ipynb`.
3. In the right sidebar **Settings**, set:
   - **Accelerator:** `GPU T4 x2`
   - **Internet:** `On`
4. Click **Run All** and download `smartlearn_dl_models.zip` from the **Output** panel.
