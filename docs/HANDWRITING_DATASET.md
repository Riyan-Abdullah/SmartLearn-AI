# SmartLearn AI — Handwriting Dataset Documentation (IAM Database 3.0)

## Primary Dataset Source

- **Dataset Name:** *The IAM-database: an English sentence database for offline handwriting recognition* (`IAM Handwriting Database 3.0`)
- **Official Zenodo Mirror (Open Access):** https://zenodo.org/records/19003721
- **Original Portal (FKI, University of Bern):** https://fki.tic.heia-fr.ch/databases/iam-handwriting-database
- **DOI:** `10.1007/s100320200071`
- **Publication Date:** `2002-11-01`
- **Creators:** Urs-Viktor Marti, Horst Bunke

## License & Citation Requirements

- **Access Right:** `open` (migrated from the former FKI website with permission of the original authors)
- **License:** **Creative Commons Attribution–NonCommercial 4.0 International (`CC BY-NC 4.0`)**
  - Free for **non-commercial research and educational use only**.
  - Redistribution in Git is disabled (`data/handwriting/raw/*` and `data/handwriting/processed/*` are excluded in `.gitignore`).
- **Required Citation:**
  > U. Marti and H. Bunke. *The IAM-database: An English Sentence Database for Off-line Handwriting Recognition.* International Journal on Document Analysis and Recognition, Volume 5, pages 39–46, 2002.

## Downloaded Files & Verified Checksums (`data/handwriting/raw/`)

Only the two archives required for word-level recognition were downloaded (avoiding >5.7 GB of unneeded full-page/line/sentence archives):

| Filename | Format | Exact Size (Bytes) | Expected MD5 (Zenodo) |
|----------|--------|-------------------|-----------------------|
| `words.tar` | Uncompressed TAR | `1,247,580,160` | `4a71f8709d89733580bffbe83e072a29` |
| `ascii.tar` | Uncompressed TAR | `7,802,880` | `67eb823a5204e5924481e15089adbbdd` |

## Expected Directory Layout After Extraction

```text
data/handwriting/raw/
├── words.tar
├── ascii.tar
├── words/
│   ├── a01/a01-000u/a01-000u-00-00.png
│   └── ...
├── words.txt        (or ascii/words.txt)
└── forms.txt        (or ascii/forms.txt)
```

## Notes on Dataset Splitting

- Splits are **writer-independent** (`70% Train / 15% Validation / 15% Test`) using official `writer_id` values from `forms.txt`.
- No writer and no image path appears in more than one split.
- Split manifests are saved under `data/handwriting/splits/` (`train.csv`, `val.csv`, `test.csv`).

## Reproducing Exploration, Training & Evaluation

```powershell
.\venv\Scripts\Activate.ps1
jupyter nbconvert --to notebook --execute --inplace notebooks\SmartLearn_AI_DL_Data_Exploration.ipynb
python -m deep_learning.train --epochs 25 --batch-size 32 --lr 0.001
python -m deep_learning.evaluate
```
