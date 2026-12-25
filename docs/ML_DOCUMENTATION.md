# SmartLearn AI — Machine Learning Documentation

Notebook: [`notebooks/SmartLearn_AI_ML.ipynb`](../notebooks/SmartLearn_AI_ML.ipynb)  
Metadata: [`ml_models/model_metadata.json`](../ml_models/model_metadata.json)  
Inference Service: [`academics/services/ml_service.py`](../academics/services/ml_service.py)

---

## 1. Problem Formulation & Features

- **Training Dataset:** UCI Student Performance — Math (`data/raw/student-mat.csv`, 395 rows).
- **Split Strategy:** 80% train / 20% test (`random_state=42`; **stratified** for classification).
- **Legitimate Pre-Final-Grade Predictors (5):**
  `["studytime", "failures", "absences", "G1", "G2"]`
- **No Target Leakage:** `G3` and features derived from `G3` are strictly excluded from inputs `X`.
- **Pipeline Architecture:** Every candidate uses a scikit-learn `Pipeline` bundling `SimpleImputer(strategy="median")` (plus `StandardScaler()` for linear/logistic models) with the estimator so inference mirrors training exactly.

## 2. Project-Defined Performance Categories

Mapped from actual or predicted `G3` (0–20):
- **Low:** `0–9`
- **Developing:** `10–13`
- **Good:** `14–16`
- **Excellent:** `17–20`

*(These are SmartLearn AI project definitions, not official UCI classifications.)*

## 3. Regression Results — Final Grade Prediction (`G3`, 0–20)

| Model | 5-Fold CV MAE | Train R² | Test MAE | Test RMSE | Test R² | Overfit Gap (R²) |
|-------|---------------|----------|----------|-----------|---------|------------------|
| Linear Regression | 1.1609 | 0.8380 | 1.3394 | 2.1134 | 0.7822 | 0.0559 |
| **Random Forest Regressor (Selected)** | **0.9908** | **0.9457** | **1.0666** | **1.6554** | **0.8664** | **0.0794** |
| Gradient Boosting Regressor | 1.0119 | 0.9252 | 1.0675 | 1.7218 | 0.8554 | 0.0698 |

**Selection Reason:** `Random Forest Regressor` (`n_estimators=200, max_depth=6`) achieved the lowest 5-fold CV MAE (`0.9908`), lowest Test RMSE (`1.6554`), lowest Test MAE (`1.0666`), and highest Test R² (`0.8664`) with a modest train–test R² gap (`0.0794`).

Saved artifact: `ml_models/final_grade_model.joblib`  
Visualization: `reports/figures/08_regression_actual_vs_predicted.png`

## 4. Classification Results — At-Risk Student Detection (`G3 < 10`)

Class balance in Math dataset: **265 Not At Risk (67.1%)**, **130 At Risk (32.9%)**.

| Model | 5-Fold CV Recall | Train Acc | Test Acc | Precision | Recall (At-Risk) | F1 | ROC-AUC | Overfit Gap (Acc) |
|-------|------------------|-----------|----------|-----------|------------------|----|---------|-------------------|
| Logistic Regression | 0.8186 | 0.9114 | 0.9114 | 0.8800 | 0.8462 | 0.8627 | 0.9790 | 0.0000 |
| **Random Forest Classifier (Selected)** | **0.8948** | **0.9684** | **0.9114** | **0.8519** | **0.8846** | **0.8679** | **0.9790** | **0.0570** |
| Gradient Boosting Classifier | 0.8552 | 0.9589 | 0.9114 | 0.8800 | 0.8462 | 0.8627 | 0.9768 | 0.0475 |

**Selection Reason:** All three classifiers tied on Test Accuracy (`0.9114`). Prioritizing **Recall for At-Risk students** (to avoid missing students needing support), `Random Forest Classifier` achieved the highest Test Recall (`0.8846`), highest 5-fold CV Recall (`0.8948`), highest F1 (`0.8679`), and tied highest ROC-AUC (`0.9790`) with an acceptable overfitting gap (`0.0570`).

**Confusion Matrix (Test Set, n=79):**
```text
[[TN=49, FP=4],
 [FN=3,  TP=23]]
```
- Correctly flagged **23 of 26** actual At-Risk students (`FN = 3`).

Saved artifact: `ml_models/at_risk_model.joblib`  
Visualization: `reports/figures/09_classification_confusion_matrix.png`

## 5. Django Inference Workflow

- `academics/services/ml_service.py` loads `joblib` pipelines lazily with process caching and validates every input against the feature list and domain ranges stored in `model_metadata.json`.
- Only the 5 UCI-trained features (`studytime`, `failures`, `absences`, `G1`, `G2`) are passed from `AcademicRecord.get_ml_features()`.
- SmartLearn custom fields (`attendance_percentage`, `assignment_score`, `study_hours_per_week`) are **never** fed to these UCI models.
- Missing `G1` or `G2` returns `"Insufficient academic data for prediction."`
- Missing/corrupted model files return `"Prediction service is temporarily unavailable."` without exposing paths or tracebacks.
- Every prediction displayed in the UI is explicitly labeled as an **ML Estimate**, not a guarantee.

## 6. Limitations

1. Small dataset (`n=395` Math students from two Portuguese secondary schools in 2005–2006) — predictions may not generalize directly to other universities or grading systems without retraining on real institutional data.
2. `G1` and `G2` dominate predictive power (`r=0.801`, `r=0.905`); early-semester predictions without period grades are intentionally disabled (`"Insufficient academic data for prediction."`).
3. Custom SmartLearn features (`attendance_percentage`, `assignment_score`, `study_hours_per_week`) are collected now for dashboards and future model retraining.

## 7. How to Reproduce Training

```powershell
.\venv\Scripts\Activate.ps1
jupyter nbconvert --to notebook --execute --inplace notebooks\SmartLearn_AI_EDA.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks\SmartLearn_AI_ML.ipynb
```
