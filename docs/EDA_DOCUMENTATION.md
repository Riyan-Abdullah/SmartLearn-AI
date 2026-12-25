# SmartLearn AI — Exploratory Data Analysis (EDA) Documentation

Notebook: [`notebooks/SmartLearn_AI_EDA.ipynb`](../notebooks/SmartLearn_AI_EDA.ipynb)  
Executed top-to-bottom cleanly with `jupyter nbconvert --execute --inplace`.

---

## 1. Datasets Inspected

Both CSV files from the official UCI Student Performance archive were loaded separately using `sep=";"` and `encoding="utf-8"` (confirmed 32 semicolons and 0 commas in both headers):

| Dataset | Rows | Columns | Missing Values | Exact Duplicates | `G3 == 0` Rows |
|---------|------|---------|----------------|------------------|----------------|
| `student-mat.csv` (Math — Primary ML) | **395** | 33 | **0** | **0** | 38 (9.6%) |
| `student-por.csv` (Portuguese — EDA) | **649** | 33 | **0** | **0** | 15 (2.3%) |

- **Data types (both datasets):** 17 string (`str`) columns, 16 integer (`int64`) columns (`G1`, `G2`, `G3` all parsed cleanly as `int64`).
- **Overlap warning:** Joining on UCI's documented key columns matched **382 student profiles** appearing in both Math and Portuguese datasets, confirming the two files must **not** be concatenated as independent individuals.

## 2. Cleaning & Data Preservation Decisions

- **Missing values:** None found in either dataset.
- **Duplicates:** None found within either dataset individually.
- **Zero final grades (`G3 == 0`):** Retained as valid recorded observations (38 in Math, 15 in Portuguese) rather than silently removed.
- **Outliers (IQR method, Math dataset):**
  - `absences`: IQR = 8.00, bounds `[-12.00, 20.00]`, **15** outliers (max absences = `75`). Retained because high absence counts represent real students needing support.
  - `G1`: IQR = 5.00, bounds `[0.50, 20.50]`, **0** outliers.
  - `G2`: IQR = 4.00, bounds `[3.00, 19.00]`, **13** outliers.
  - `G3`: IQR = 6.00, bounds `[-1.00, 23.00]`, **0** outliers.

## 3. Actual Quantitative Findings

### Grade Summary Statistics
- **Math (`G3`):** Mean = **10.42**, Median = **11.00**, Std = **4.58**; At-Risk (`G3 < 10`) = **130 / 395 (32.9%)**.
- **Portuguese (`G3`):** Mean = **11.91**, Median = **12.00**, Std = **3.23**; At-Risk (`G3 < 10`) = **100 / 649 (15.4%)**.

### Correlations with Final Math Grade (`G3`)
| Feature | Pearson `r` (or Spearman `rho`) | Interpretation |
|---------|---------------------------------|----------------|
| `G2` | `r = 0.905` | Strongest positive predictor |
| `G1` | `r = 0.801` | Very strong positive predictor |
| `failures` | `r = -0.360` | Moderate negative relationship |
| `Medu` | `r = 0.217` | Weak positive relationship |
| `age` | `r = -0.162` | Weak negative relationship |
| `Fedu` | `r = 0.152` | Weak positive relationship |
| `goout` | `r = -0.133` | Weak negative relationship |
| `traveltime` | `r = -0.117` | Weak negative relationship |
| `studytime` | `r = 0.098` (Spearman `rho = 0.105`, `p = 0.0367`) | Small statistically significant positive association |
| `absences` | `r = 0.034` (`p = 0.4973`), Spearman `rho = 0.018` (`p = 0.7254`) | Near-zero linear relationship across the full cohort |

### Categorical Highlights (Math `G3`)
- **`higher` (wants higher education):** `yes` (n=375) mean **10.61** vs `no` (n=20) mean **6.80**.
- **`internet` at home:** `yes` (n=329) mean **10.62** vs `no` (n=66) mean **9.41**.
- **`address`:** Urban `U` (n=307) mean **10.67** vs Rural `R` (n=88) mean **9.51**.
- **`sex`:** Male `M` (n=187) mean **10.91** vs Female `F` (n=208) mean **9.97**.
- **`school`:** `GP` (n=349) mean **10.49** vs `MS` (n=46) mean **9.85**.
- **`schoolsup` (extra school support):** `no` (n=344) mean **10.56** vs `yes` (n=51) mean **9.43** *(note: correlation does not imply causation — students already struggling often receive extra support)*.

## 4. Saved Visualizations (`reports/figures/`)

1. `01_final_grade_distribution.png` — Final grade histograms & KDE for Math and Portuguese
2. `02_study_time_vs_g3.png` — Weekly study time category vs final Math grade boxplot + stripplot
3. `03_absences_vs_g3.png` — Absences vs G3 scatter plot colored by At-Risk status
4. `04_previous_grades_vs_g3.png` — Regression plots for G1 vs G3 and G2 vs G3
5. `05_correlation_heatmap.png` — Lower-triangle Pearson correlation heatmap (Math)
6. `06_categorical_features_vs_g3.png` — Boxplots across 6 categorical attributes
7. `07_outliers_investigation.png` — Boxplots showing absences and grade distributions/outliers
