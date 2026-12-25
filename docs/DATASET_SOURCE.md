# SmartLearn AI — Dataset Source Documentation

## Official Source

- **Dataset Name:** Student Performance Data Set (UCI Machine Learning Repository, ID 320)
- **Information Page:** https://datalab-12.ics.uci.edu/dataset/320/student%2Bperformance
- **Direct Archive Download:** https://archive.ics.uci.edu/ml/machine-learning-databases/00320/student.zip
- **Authors:** Paulo Cortez and Alice Silva (2008), *Using Data Mining to Predict Secondary School Student Performance*, University of Minho, Portugal.

## Files Saved Under `data/raw/`

| File | Description | Notes |
|------|-------------|-------|
| `student.zip` | Original downloaded archive | Preserved unmodified |
| `student-mat.csv` | Mathematics course dataset | **Primary ML training dataset** (395 rows, 33 columns, `;`-delimited) |
| `student-por.csv` | Portuguese language course dataset | Used for supplementary EDA (649 rows, 33 columns, `;`-delimited) |
| `student.txt` | Official UCI attribute descriptions | Included in archive |
| `student-merge.R` | Official R script documenting overlap | Included in archive |

## Important Format & Data Integrity Notes

- **Delimiter:** Semicolon (`;`), **not** comma (`,`).
- **Encoding:** UTF-8 / ASCII compatible.
- **Overlapping Students:** Per `student.txt`, **382 students appear in both datasets** (Math and Portuguese). Therefore, the two CSV files are **not** combined blindly as independent individuals.
- **Separation from Real SmartLearn AI Data:** Public UCI datasets are stored exclusively under `data/raw/` for offline EDA and ML training. They are **never** imported as fake user accounts in Django's SQLite database.

## Key Features Used in Initial SmartLearn AI Models

| UCI Column | Type | Scale / Meaning | Mapped `AcademicRecord` Field |
|------------|------|-----------------|-------------------------------|
| `studytime` | Integer | `1` (<2h), `2` (2–5h), `3` (5–10h), `4` (>10h) | `study_time_category` |
| `failures` | Integer | Past class failures (`0`–`4`, where `4` means ≥4) | `past_failures` |
| `absences` | Integer | Number of school absences (`0`–`93` in UCI Math) | `absences` |
| `G1` | Integer | First period grade (`0`–`20`) | `first_period_grade` |
| `G2` | Integer | Second period grade (`0`–`20`) | `second_period_grade` |
| `G3` | Integer | Final grade (`0`–`20`) — **Target only, never an input** | *(Target variable)* |

## Custom SmartLearn AI Fields (Not in UCI Dataset)

The UCI dataset does **not** contain:
- `attendance_percentage` (0–100%)
- `assignment_score` (0–100%)
- `study_hours_per_week` (exact numeric hours)

These fields are stored in `academics.AcademicRecord` for dashboards and future model retraining once real institutional records exist. They are **never** passed into the UCI-trained ML models.
