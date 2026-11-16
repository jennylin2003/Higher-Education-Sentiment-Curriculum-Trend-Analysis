# Higher-Education-Sentiment-Curriculum-Trend-Analysis

**Lead Data Researcher:** Jenny Lin (Baruch College & Grove School of Engineering, CUNY)  
**Faculty Advisor:** Dr. Claude Brathwaite  
**Presented At:** CUNY Undergraduate Research Celebration • HIPE End-of-Year Symposium • Baruch Research & Creative Inquiry Expo  

---

## Overview
An end-to-end data engineering and Natural Language Processing (NLP) pipeline analyzing **1,619,525 unstructured student reviews across 87 public and private U.S. institutions** (including CUNY, SUNY, NYU, University of Michigan, and WPI). 

The project examines longitudinal shifts in student sentiment, classroom modality (pre-, during-, and post-COVID), STEM vs. non-STEM course dynamics, and emerging curriculum signals (AI, data analytics, healthcare) from 2005 through 2026.

---

## Key Methodology & Pipeline Architecture

### 1. Data Ingestion & Quality Auditing (`src/`, `01_data_ingestion_and_audit.ipynb`)
* **Automated Extraction:** Built a paginated Python ingestion pipeline with checkpointing, jittered rate-limiting, and early date-cutoff optimization to collect longitudinal review records across 87 institutions.
* **Data Hygiene & Deduplication:** Audited historical scrapes to resolve cross-campus ID leakage, department misattributions, missing institutional metadata, and duplicate records—standardizing schemas across **23 CUNY institutions (777,994 reviews)**, SUNY campuses, and national peer benchmarks.

### 2. NLP Preprocessing & Modeling (`02_nlp_sentiment_and_topic_modeling.ipynb`)
* **Text Preprocessing:** Tokenization, stopword/noise filtering, and normalization tailored to informal student course evaluations.
* **Sentiment & Grievance Typology:** Quantified longitudinal sentiment trajectories and categorized negative review drivers across modality shifts (in-person vs. online/hybrid) and grading/workload expectations.
* **Topic Modeling:** Applied unsupervised topic modeling to surface evolving student discourse around AI tools, technical curricula, and instructional support.

### 3. Institutional & STEM Cohort Benchmarking (`03_temporal_and_stem_cohort_analysis.ipynb`)
* **Normalized Review Density:** Calculated review rates per 1,000 enrolled students to compare engagement across varying campus sizes and project-based vs. lecture-based engineering programs.
* **STEM Prefix Filtering:** Isolated **143,028+ STEM reviews** across engineering cohorts to evaluate disciplinary differences in student feedback.

---

## Tech Stack
* **Languages:** Python (Pandas, NumPy, Requests), SQL
* **NLP & Analytics:** Scikit-learn, NLTK / spaCy, Topic Modeling, Sentiment Analysis
* **Visualization & Reporting:** Matplotlib, Seaborn, Tableau, Sigma

---

## Note on Data Privacy & Usage
To respect platform terms of service and individual privacy, raw review text and identifiable instructor records are excluded from this repository. All scripts demonstrate pipeline architecture, data-cleaning logic, and aggregated institution-level research workflows.
