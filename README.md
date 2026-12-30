# Higher Education Sentiment & STEM Progression Analysis

**Lead Data Researcher:** Jenny Lin (Baruch College & Grove School of Engineering, CUNY)  
**Faculty Advisor:** Dr. Claude Brathwaite  
**Presented At:** CUNY Undergraduate Research Celebration • HIPE End-of-Year Symposium • Baruch Research & Creative Inquiry Expo

---

## Overview
This repository contains the data collection and analysis scripts for a multi-institutional study of **1,626,397** RateMyProfessors (RMP) reviews across **87 U.S. institutions** (23 CUNY campuses, 60 SUNY campuses, and 4 private/peer universities: NYU, University of Michigan, WPI, and Arcadia).

The project evaluates whether student-generated reviews can serve as a directional friction sensor for STEM course progression across pre-COVID, during-COVID, and post-COVID windows—without overclaiming learning outcomes, attrition, or clinical burnout.

## Repository Structure

### Data Collection (GraphQL Scrapers)
* `suny_schools_script.py` — Automated RMP GraphQL scraper for 60 SUNY institutions
* `nyu_script.py` — Automated scraper for New York University (CAS & Tandon)
* `umich_script.py` — Automated scraper for University of Michigan
* `wpi_script.py` — Automated scraper for Worcester Polytechnic Institute
* `arcadia_script.py` — Automated scraper for Arcadia University

### Analysis & Visualization
* `full_analysis.py` — Core data hygiene, deduplication, course-code alias normalization, enrollment-normalized review rates, and institutional cohort aggregations
* `analysis_continued.py` — Follow-up case studies, leave-one-professor-out (LOPO) sensitivity checks, lexical screens, and presentation/paper figure generation

## Key Methodology & Guardrails
* **Data Hygiene:** Deduplicated records using composite keys, resolved cross-campus professor ID leakage, and filtered department misattributions (e.g., Stony Brook Dental/Medicine records).
* **Enrollment Normalization:** Normalized raw review counts against official fall undergraduate enrollment denominators (reviews per 1,000 undergraduates) to enable cross-campus comparisons.
* **Course Extraction & Aliases:** Standardized course prefixes and numbering conventions across institutional catalogs (e.g., mapping CCNY `CE 231` and `CE 23100` to Statics) and enforced an `n >= 20` sparse-cell threshold for main quantitative claims.
* **Robustness Checks:** Applied leave-one-professor-out (LOPO) sensitivity tests to verify that course-level signals (such as Baruch's entry programming pathway and CCNY Civil Engineering) are not driven solely by a single high-volume instructor profile.

## Tech Stack
* **Languages & Data:** Python (`pandas`, `numpy`, `requests`)
* **Visualization:** `matplotlib`, `seaborn`

## Datasets & Privacy Note
Due to GitHub file size limits and to respect platform terms of service and individual privacy, raw scraped review files and identifiable instructor records are excluded from this repository.

Aggregated datasets and supporting tables are available via the project data repository: **[Insert Dropbox / Google Drive Link Here]**
