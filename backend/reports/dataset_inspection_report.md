# Dataset inspection report

Inspection date: 2026-12-06  
Project path: `fourth_year_project`  
Inspector: Phase 1 of the Placement Readiness Analyzer build  

The project directory contained only the `datasets/` folder. There was no application code, database, or model artifact before this inspection.

## 1. Files present

| File | Size | Format | Role |
|---|---:|---|---|
| `datasets/train.csv` | 43.3 MB | CSV | ATS pair split (train) |
| `datasets/validation.csv` | 10.7 MB | CSV | ATS pair split (validation) |
| `datasets/dataset_metadata.json` | 1.9 KB | JSON | Card for the ATS score dataset |
| `datasets/ats_data_fixed_quality_report.json` | 832 B | JSON | Quality stats for an upstream `ats_data_fixed` file that is **not** in this folder |
| `datasets/README (1).md` | 11.8 KB | Markdown | Hugging Face card: resume-ats-score-v1-en |
| `datasets/gitattributes (1)` | 2.6 KB | Git LFS rules | Points at `train.csv`, `validation.csv`, `ats_data_fixed.csv` |
| `datasets/cv.csv` | 194.0 MB | CSV | Candidate profiles + 768-d embeddings |
| `datasets/job.csv` | 32.9 MB | CSV | Job postings + 768-d embeddings |
| `datasets/matches.csv` | 19.7 MB | CSV | Candidate–job compatibility rows |
| `datasets/README.md` | 9.9 KB | Markdown | Hugging Face card: resume–job matching dataset |
| `datasets/gitattributes` | 2.6 KB | Git LFS rules | Points at `cv.csv`, `job.csv`, `matches.csv` |

No JSONL, Excel, Parquet, or PDF resumes were present.  
`ats_data_fixed.csv` is named in the quality report and in `gitattributes (1)` but was not downloaded.

These are **two datasets**. They use different schemas, score ranges, and generation methods. They must not be row-merged, and their scores must not be treated as the same target.

## 2. Dataset A — resume-ats-score-v1-en

Provenance (from `dataset_metadata.json` and `README (1).md`):

- Name: `resume-ats-score-v1-en`, version 1.0.0
- Source: derived from [cnamuangtoun/resume-job-description-fit](https://huggingface.co/datasets/cnamuangtoun/resume-job-description-fit)
- Publisher card: [0xnbk/resume-ats-score-v1-en](https://huggingface.co/datasets/0xnbk/resume-ats-score-v1-en)
- License stated on the card: **Apache-2.0**
- Language: English
- Generation date on the metadata file: 2025-10-13
- Generation method, quoted from metadata: “Paired resume-job descriptions with calculated ATS compatibility scores based on semantic similarity”
- The card states scores are **algorithmically derived, not human-annotated**

### Schema (verified by loading the CSVs)

Both `train.csv` and `validation.csv` have the same three columns. No other columns exist.

| Column | Pandas dtype | Meaning |
|---|---|---|
| `text` | string | `resume` + ` SEP ` + `job_description` |
| `ats_score` | float64 | Continuous compatibility score |
| `original_label` | string | `No Fit`, `Potential Fit`, or `Good Fit` |

Every row splits into exactly two parts on ` SEP `. There are no empty texts and no exact duplicate rows.

### Counts

| Split | Rows | Missing cells | Exact duplicate rows |
|---|---:|---:|---:|
| `train.csv` | 5,099 | 0 | 0 |
| `validation.csv` | 1,275 | 0 | 0 |
| Combined | 6,374 | 0 | 0 |

Metadata claims 6,374 examples (5,099 / 1,275). That count matches.  
The quality report describes **6,865** samples and 2 duplicates removed from `ats_data_fixed`. Those 6,865 rows are not in this folder. The CSVs here are the post-filter 6,374-row release. The report’s duplicate count must not be re-applied to these files.

### Score range (measured, not copied from the card)

| Split | min | median | mean | max | std | distinct values |
|---|---:|---:|---:|---:|---:|---:|
| Train | 19.16 | 29.90 | 47.19 | 90.05 | 24.97 | — |
| Validation | 19.64 | 29.90 | 47.42 | 89.90 | 24.97 | — |
| Combined | 19.16 | — | — | 90.05 | — | 423 of 6,374 |

The card’s stated range (18.28–90.68, mean 47.19) is the pre-split `ats_data_fixed` distribution. The files on disk are slightly tighter.

### Label distribution does not match the card’s bins

The card says:

- No Fit: score &lt; 40
- Potential Fit: 40–70
- Good Fit: &gt; 70

Measured score ranges inside each label:

| Label | Train n | Train min–max | Validation n | Validation min–max |
|---|---:|---|---:|---|
| No Fit | 2,565 | 19.16–30.26 | 641 | 19.64–29.90 |
| Potential Fit | 1,273 | 50.00–60.36 | 319 | 50.00–59.90 |
| Good Fit | 1,261 | 78.66–90.05 | 315 | 79.85–89.90 |

Combined histogram gaps:

- **0 rows** with score in (30.26, 50)
- **0 rows** with score in (60.36, 78.66)

So the label is three separated clusters around ~25, ~55, and ~85, not a smooth 0–100 ATS distribution and not the 40/70 cutoffs printed on the card. `original_label` is a coarse bin of `ats_score`. Using it as an extra input would leak the target.

### Identity leakage in the published split

| Check | Result |
|---|---|
| Exact `text` overlap between train and validation | 0 |
| Unique resumes in train / validation | 735 / 467 |
| Resumes that appear in **both** splits | **424** (90.8% of validation resumes) |
| Unique jobs in train / validation | 310 / 264 |
| Jobs that appear in **both** splits | **254** (96.2% of validation jobs) |
| Duplicate resume texts inside train | 4,364 of 5,099 rows are repeats of an earlier resume |
| Duplicate job texts inside train | 4,789 of 5,099 rows are repeats of an earlier job |

A random or published row split lets the same resume (and almost the same jobs) sit in training and validation. Reported accuracy on that split would overstate generalization to a new student resume. Training must group by resume identity. Job identity should be reported as a second, stricter split because jobs also repeat.

### Text quality

| Measure | Train |
|---|---|
| Resume length mean / min / max | 5,734 / 23 / 14,973 chars |
| Job length mean / min / max | 2,739 / 73 / 11,470 chars |
| Resumes shorter than 200 characters | 1 (`Understanding of C, C`) |
| Rows containing ` SEP ` | 5,099 / 5,099 |

Resumes are long (often 4k–7k characters). One resume fragment is too short to support skill or section features and should be dropped in cleaning.

### What this dataset is suitable for

`ats_score` is a **continuous** column, so a `RandomForestRegressor` can be trained. It is **not** a verified employer ATS label.

Consequences:

- The model may learn to approximate the publisher’s semantic-similarity scorer.
- Features that are themselves embedding cosine scores from the same generator would be circular. This dataset does **not** ship those component features or embeddings. Features must be recomputed from `text`.
- Evaluation must say “agreement with a derived semantic compatibility score”, not “official ATS accuracy”.
- A model can look strong just by separating the three clusters. MAE, RMSE, R², and Pearson correlation will all be reported, plus error inside each cluster.

`original_label` is not a regression target. It is a deterministic bin of `ats_score` with gaps the card does not describe.

## 3. Dataset B — resume–job matching tables

Provenance (from `datasets/README.md`):

- Three tables: candidates, jobs, and positive compatibility edges
- Front-matter license tag: `mit`
- Body of the same file: “Please update the dataset license before publishing” and a citation URL placeholder `https://huggingface.co/datasets/<your-username>/<your-dataset-name>`
- Embedding model that produced the 768-d vectors is **not named**
- No person names were inspected for this report; resume text should still be treated as personal data and must not be committed into application fixtures

License and authorship are incomplete. Use this dataset for offline feature research and as a skill/job catalog. Do not present it as a fully attributed public training set until the source repository is confirmed.

### `cv.csv` — 9,544 rows, 11 columns, 0 missing, 0 duplicate rows

| Column | dtype | Notes from inspection |
|---|---|---|
| `candidate_id` | string | 9,544 unique |
| `source_row` | int | Source index |
| `target_position` | string | 28 distinct titles |
| `resume_text` | string | 493–3,000 chars (mean 1,398). Not the same texts as dataset A |
| `clean_skills` | string | JSON list encoded as text |
| `clean_skills_json` | string | **Identical** to `clean_skills` on every row |
| `education_text` | string | Free text, sometimes mixed with list-like fragments |
| `experience_text` | string | Free text; sample rows repeat fragments |
| `years_experience` | float | 0–31, mean 5.55, median 5 |
| `inferred_category` | string | See counts below |
| `embedding` | string | 768 floats. Not loaded in full (file is 194 MB) |

`clean_skills_json` parses as a JSON list on all 9,544 rows (0 to 80 skills, mean 28.5). **20 rows have an empty skill list.**

Category counts: INFORMATION-TECHNOLOGY 8,140; FINANCE 1,010; SALES 215; BUSINESS-DEVELOPMENT 83; HR 80; UNKNOWN 16.

### `job.csv` — 1,167 rows, 10 columns, 0 missing, 0 duplicate rows

| Column | dtype | Notes |
|---|---|---|
| `job_id` | int | 1,167 unique |
| `job_title` | string | 720 distinct titles |
| `category` | string | IT 240, BUSINESS-DEVELOPMENT 239, FINANCE 236, SALES 232, HR 220 |
| `job_description` | string | 167–13,639 chars, mean 3,768 |
| `job_text` | string | Processed text. Equal to `job_description` on **0%** of rows. Mean length 2,961 |
| `clean_skills` | string | Identical to `clean_skills_json` on every row |
| `clean_skills_json` | string | JSON lists, 3–37 skills, mean 13.7, none empty |
| `education_text` | string | Requirement text |
| `years_required` | float | 0–40, mean 14.3, median 10 |
| `embedding` | string | 768 floats (confirmed on a sample) |

`years_required` is not a clean label: 145 jobs require 0 years, 350 require more than 20, and 214 require at least 30. Those values look like extraction noise. Do not train a model to predict them, and do not treat them as ground-truth experience requirements without a cap and a parser check.

### `matches.csv` — 122,560 rows, 13 columns, 0 missing, 0 duplicate pairs

| Column | dtype | min | max | mean |
|---|---|---:|---:|---:|
| `candidate_id` | string | — | — | 9,532 distinct |
| `job_id` | int | — | — | 1,164 distinct |
| `final_score` | float | 0.430 | 0.756 | 0.586 |
| `raw_score` | float | 0.306 | 0.652 | 0.436 |
| `label_strength` | string | — | — | weak 51,150; medium 70,636; strong 774 |
| `semantic_score` | float | 0.581 | 0.918 | 0.781 |
| `skill_score` | float | 0.000 | 0.617 | 0.058 |
| `position_score` | float | 0.023 | 1.000 | 0.266 |
| `category_score` | float | 0.000 | 1.000 | 0.885 |
| `experience_score` | float | 0.000 | 1.000 | 0.676 |
| `education_score` | float | 0.300 | 1.000 | 0.897 |
| `candidate_rank` | int | 1 | 122 | 9.36 |
| `candidate_rank_pct` | float | 0.383 | 1.000 | 0.935 |

Join check:

- Every match candidate exists in `cv.csv`. 12 candidates have no match row.
- Every match job exists in `job.csv`. 3 jobs have no match row.
- There are **no negative pairs**. `label_strength` is only `weak_positive`, `medium_positive`, `strong_positive`.
- Label bands on `final_score` do not overlap: weak ≤ 0.58, medium up to 0.68, strong above 0.68. The label is a bin of `final_score`.

Pearson correlation of components with `final_score`:

| Feature | Correlation with `final_score` |
|---|---:|
| `raw_score` | 0.914 |
| `candidate_rank_pct` | 0.758 |
| `experience_score` | 0.370 |
| `semantic_score` | 0.284 |
| `skill_score` | 0.273 |
| `position_score` | 0.272 |
| `category_score` | 0.186 |
| `education_score` | 0.132 |

`raw_score` and `candidate_rank_pct` move almost in lockstep with `final_score`. They are alternate views of the same matching formula, not independent evidence. `skill_score` is near zero for most pairs (mean 0.058), so it is a weak and skewed component.

## 4. Column roles

| Role | Dataset A | Dataset B | Decision |
|---|---|---|---|
| Resume text | Left side of `text` before ` SEP ` | `cv.resume_text` | Parse at runtime from uploads. Use dataset text only for training |
| Job description | Right side of `text` after ` SEP ` | `job.job_description` (raw) and `job.job_text` (processed) | Do not assume the two job fields are interchangeable |
| Regression target | `ats_score` | none that is on a 0–100 ATS scale | See section 5 |
| Classification label | `original_label` | `label_strength` | Derived bins. Do not use as model inputs |
| Skill lists | not provided | `clean_skills_json` | Seed the skill taxonomy. Do not treat list membership as a human annotation |
| Precomputed similarity | not provided | `semantic_score` and 768-d `embedding` | Do not use as features when the prediction target was built from similarity |
| Experience | not a column | `years_experience`, `years_required` | Candidate years look usable as a noisy numeric. Job years need capping |
| Education | inside free text | `education_text` | Extract with rules; text is messy |

## 5. Machine-learning target

**Primary target:** `ats_score` from dataset A.

Reasons:

- It is continuous and present on every row.
- The product needs a 0–100 compatibility number. This column is already on that scale (observed about 19–90).
- Resume and job text are both in the row, so features can be rebuilt without joining another file.

**Not selected:**

| Candidate | Why it is rejected as the ATS target |
|---|---|
| `original_label` | Three bins of `ats_score`. Classification would hide the score the UI must show |
| `matches.final_score` | Range 0.43–0.76, positive pairs only, different formula from dataset A |
| `matches.raw_score` | Same family as `final_score` (correlation 0.91) |
| `label_strength` | Thresholds of `final_score`. Only positive classes |
| Any `*_score` column in `matches.csv` | These are inputs to the publisher’s formula. Predicting `final_score` from them reconstructs that formula (leakage) |
| `candidate_rank` / `candidate_rank_pct` | Rank within a candidate’s retrieved list, correlation 0.76 with `final_score` |
| `years_required` | Noisy (values up to 40) and not an ATS score |

**Do not merge** dataset A and dataset B into one training table. They do not share identifiers, text length profiles, or score definitions. Dataset B is a catalog and a leakage case study. Dataset A is the regression source.

### Leakage controls for training

1. Ignore the published train/validation files as the evaluation split. Pool the 6,374 rows, drop the unusable 23-character resume, then split by resume text so no resume string is in more than one of train, validation, and test.
2. Do not feed `original_label`, `ats_score`, or any match-table score into the feature vector.
3. Do not load dataset B embeddings into the regressor. The embedding model is unnamed, and dataset A’s label is defined as semantic similarity.
4. Compute features from text with code that will also run on a student upload: skill coverage, TF-IDF cosine, section structure, education overlap, experience overlap, project-term overlap.
5. Fit TF-IDF and any skill statistics on the training resumes and jobs only.
6. Compare Random Forest with linear regression on the same features and the same grouped split.
7. Report a second metric: correlation between TF-IDF cosine and `ats_score`. If that correlation is extreme, the forest is mostly imitating a similarity function and the UI must say so.

### What a trustworthy label would still require

The current target is good enough to train and to show a transparent derived score. It is not good enough to claim placement prediction. Additional labels that are **not** in this folder:

- Human or recruiter ratings on the same resume–job pairs
- Scores exported from a real ATS, with the vendor and rubric named
- Negative (rejected) pairs, not only positive matches
- Placement outcomes (interview, offer) if the readiness index is ever validated

Until those exist, the product score is an **application compatibility estimate**, and the Placement Readiness Index is an application-defined index.

### Production scoring rule

When the grouped-split Random Forest beats linear regression on MAE and the test R² is stable, the API loads `backend/ml/saved_models/ats_model.pkl` and returns that prediction, rescaled only if needed to 0–100, plus the feature breakdown.

If the forest does not beat the linear baseline, or if it only separates the three clusters, the API still returns a score, but the method flag is `transparent_baseline`: a documented weighted sum of the same features (skill coverage, semantic/TF-IDF similarity, structure, education, experience, projects). The forest artifact is still saved with its failed comparison so the limitation stays visible. No score is hardcoded.

## 6. Preprocessing pipeline (designed from these schemas)

Dataset A:

1. Split `text` on the first ` SEP ` into `resume_text` and `job_text`.
2. Normalize whitespace. Keep original case only for acronyms; matching uses a lowercase copy.
3. Drop rows with resume or job text under 200 characters.
4. Deduplicate exact pairs.
5. Assign `resume_group` = hash of normalized resume text.
6. Group split: 70% train / 15% validation / 15% test by group.
7. Extract skills with a taxonomy seeded from `job.csv` / `cv.csv` skill lists and a curated alias map (Python vs. py, JS vs. JavaScript). Alias map is hand-written, not inferred as a column.
8. Features listed in section 5. No dataset B score columns.

Dataset B, separate from training labels:

1. Parse `clean_skills_json`. Drop empty lists from the taxonomy seed (20 candidates).
2. Cap `years_required` at 15 for any downstream heuristic and keep the raw value in the inspection tables.
3. Use `job_title`, `category`, and skill lists to populate predefined roles in the app.
4. Leave embeddings on disk. Do not parse all 9,544 vectors into the training matrix.

Sentence-Transformers are for **runtime** semantic similarity between an uploaded resume and a pasted job, as an explained component. They are not fine-tuned in v1, because fine-tuning on a similarity-generated label would copy the label generator. The regressor consumes a fixed embedding cosine only as one feature, fitted without updating the encoder, and only if that feature is also available at inference with the same model name (`sentence-transformers/all-MiniLM-L6-v2`). If the model cannot be downloaded in this environment, TF-IDF cosine is the semantic feature and the report records that fallback.

## 7. Phase 1 conclusion

- Schemas were read from the files, not assumed.
- The regression target is `ats_score`.
- The published validation split is not usable as evidence of generalization.
- Dataset B must not be used to train the ATS regressor.
- Both score systems are generated. The UI will say that explicitly.

Next phase: database schema, service layout, and project skeleton. Model training happens after resume and job text can be passed through the same feature code the API will use.
