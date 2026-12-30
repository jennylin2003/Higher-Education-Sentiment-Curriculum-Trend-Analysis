from __future__ import annotations

import base64
import json
import random
import time
import traceback
from datetime import datetime, date, timezone
from pathlib import Path
import re

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# ---------- config ----------
CUTOFF_END = datetime.now(timezone.utc).date()  # Only ignore future-dated reviews

OUT_DIR = Path("/content/All_SUNY_Schools_RMP_Scrape")
try:
    from google.colab import drive
    drive.mount("/content/drive", force_remount=False)
    drv = Path("/content/drive/MyDrive/All_SUNY_Schools_RMP_Scrape")
    drv.mkdir(parents=True, exist_ok=True)
    OUT_DIR = drv
    print("Checkpoints will persist on Google Drive:", OUT_DIR)
except Exception:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print("Drive not mounted — checkpoints live locally in:", OUT_DIR)

OUT_CSV = OUT_DIR / "all_suny_schools_full_history.csv"
CHECKPOINT = OUT_DIR / "scrape_checkpoint_all_suny_full.json"
ERROR_LOG = OUT_DIR / "scrape_errors_all_suny_full.log"
AUDIT_CSV = OUT_DIR / "professor_audit_all_suny_full.csv"      # NEW: per-professor expected vs collected
SCHOOL_CHECK_CSV = OUT_DIR / "school_name_check.csv"           # NEW: expected college vs name RMP reports

TEST_MODE = False           # Remember to delete the scrape checkpoint file after test!!
STOP_ON_SCHOOL_MISMATCH = True  # Skip a school (and write nothing for it) if RMP's school name doesn't match
SLEEP_BASE = 0.6
SLEEP_JITTER = 0.4
BACKOFF_CAP = 180

SCHEMA = [
    "Professor ID", "Professor Name", "Department", "Course",
    "Quality", "Difficulty", "Grade", "Thumbs Up", "Thumbs Down",
    "Comment", "Date", "College",
]

AUDIT_SCHEMA = [
    "Professor ID", "Professor Name", "College", "RMP School Name",
    "Expected (numRatings)", "Collected", "Future Skipped", "Difference",
]

SUNY_SCHOOLS = [
    {"legacy_id": 958, "college": "Binghamton University (SUNY)"},
    {"legacy_id": 960, "college": "University at Buffalo (SUNY Buffalo)"},
    {"legacy_id": 971, "college": "Stony Brook University (SUNY)"},
    {"legacy_id": 957, "college": "University at Albany (SUNY Albany)"},
    {"legacy_id": 1549, "college": "SUNY Brockport"},
    {"legacy_id": 4274, "college": "Buffalo State University"},
    {"legacy_id": 961, "college": "SUNY Cortland"},
    {"legacy_id": 962, "college": "SUNY Fredonia"},
    {"legacy_id": 963, "college": "SUNY Geneseo"},
    {"legacy_id": 964, "college": "SUNY New Paltz"},
    {"legacy_id": 965, "college": "SUNY Old Westbury"},
    {"legacy_id": 966, "college": "SUNY Oneonta"},
    {"legacy_id": 967, "college": "SUNY Oswego"},
    {"legacy_id": 968, "college": "SUNY Plattsburgh"},
    {"legacy_id": 969, "college": "SUNY Potsdam"},
    {"legacy_id": 970, "college": "Purchase College (SUNY Purchase)"},
    {"legacy_id": 974, "college": "Empire State University"}, # Name updated

    # --- Technology & Specialized Colleges ---
    {"legacy_id": 4057, "college": "Alfred State College of Technology"},
    {"legacy_id": 4101, "college": "SUNY Canton"},
    {"legacy_id": 972, "college": "SUNY Cobleskill"},
    {"legacy_id": 4414, "college": "SUNY Delhi"},
    {"legacy_id": 14046, "college": "Farmingdale State College"},
    {"legacy_id": 954, "college": "SUNY Morrisville"},
    {"legacy_id": 4244, "college": "SUNY Polytechnic Institute"},
    {"legacy_id": 976, "college": "SUNY Maritime College"},
    {"legacy_id": 973, "college": "SUNY College of Environmental Science and Forestry"},

    # --- Medical & Health Science Centers ---
    {"legacy_id": 4711, "college": "SUNY Downstate Health Sciences University"}, # Name updated
    {"legacy_id": 4539, "college": "SUNY Upstate Medical University"},
    {"legacy_id": 5812, "college": "SUNY State College of Optometry"},

    # --- Statutory / Contract Colleges (Hosted at Cornell & Alfred University) ---
        # --- UPDATED: Statutory / Contract Colleges (Mapped to true parent IDs + Department Filters) ---
    {
        "legacy_id": 21,
        "college": "NYS College of Ceramics at Alfred University",
        "departments": ["Art & Design", "Ceramic Engineering", "Materials Science"]
    },
    {
        "legacy_id": 298,
        "college": "NYS College of Agriculture & Life Sciences at Cornell University",
        "departments": ["Animal Science", "Plant Biology", "Entomology", "Food Science", "Applied Economics", "Ecology", "Agriculture", "Biological Engineering"]
    },
    {
        "legacy_id": 298,
        "college": "NYS College of Human Ecology at Cornell University",
        "departments": ["Human Development", "Nutritional Sciences", "Design & Environmental Analysis", "Fiber Science"]
    },
    {
        "legacy_id": 298,
        "college": "NYS College of Veterinary Medicine at Cornell University",
        "departments": ["Veterinary Medicine", "Biomedical Sciences", "Clinical Sciences", "Immunology"]
    },
    {
        "legacy_id": 298,
        "college": "NYS School of Industrial & Labor Relations (ILR) at Cornell University",
        "departments": ["Industrial & Labor Relations", "Labor Economics", "Human Resource Studies", "Organizational Behavior"]
    },

    # --- Community Colleges (2-Year) ---
    {"legacy_id": 1642, "college": "SUNY Adirondack"},
    {"legacy_id": 1537, "college": "SUNY Broome"},
    {"legacy_id": 1812, "college": "Cayuga Community College"},
    {"legacy_id": 1867, "college": "Clinton Community College"},
    {"legacy_id": 1907, "college": "Columbia-Greene Community College"},
    {"legacy_id": 1936, "college": "Corning Community College"},
    {"legacy_id": 2000, "college": "Dutchess Community College"},
    {"legacy_id": 18446, "college": "SUNY Erie Community College"},
    {"legacy_id": 975, "college": "Fashion Institute of Technology"},
    {"legacy_id": 2059, "college": "Finger Lakes Community College"},
    {"legacy_id": 2089, "college": "Fulton-Montgomery Community College"},
    {"legacy_id": 1630, "college": "Genesee Community College"},
    {"legacy_id": 2160, "college": "Herkimer County Community College"},
    {"legacy_id": 1536, "college": "Hudson Valley Community College"},
    {"legacy_id": 2284, "college": "Jamestown Community College"},
    {"legacy_id": 2288, "college": "Jefferson Community College"},
    {"legacy_id": 11969, "college": "Mohawk Valley Community College"},
    {"legacy_id": 1629, "college": "Monroe Community College"},
    {"legacy_id": 1517, "college": "Nassau Community College"},
    {"legacy_id": 2549, "college": "SUNY Niagara (Niagara County Community College)"},
    {"legacy_id": 2556, "college": "North Country Community College"},
    {"legacy_id": 2622, "college": "Onondaga Community College"},
    {"legacy_id": 2624, "college": "SUNY Orange (Orange County Community College)"},
    {"legacy_id": 4245, "college": "Rockland Community College"},
    {"legacy_id": 2791, "college": "SUNY Schenectady"},
    {"legacy_id": 2888, "college": "Suffolk County Community College"},
    {"legacy_id": 2889, "college": "SUNY Sullivan"},
    {"legacy_id": 1579, "college": "Tompkins Cortland Community College"},
    {"legacy_id": 5125, "college": "SUNY Ulster"},
    {"legacy_id": 1397, "college": "Westchester Community College"}
]

GQL_URL = "https://www.ratemyprofessors.com/graphql"

TEACHER_SEARCH = """
query TeacherSearch($query: TeacherSearchQuery!, $count: Int!, $cursor: String) {
  newSearch {
    teachers(query: $query, first: $count, after: $cursor) {
      resultCount
      edges {
        node {
          id
          legacyId
          firstName
          lastName
          department
          numRatings
        }
      }
      pageInfo { hasNextPage endCursor }
    }
  }
}
"""

RATINGS_QUERY = """
query RatingsPage($id: ID!, $count: Int!, $cursor: String) {
  node(id: $id) {
    __typename
    ... on Teacher {
      id
      legacyId
      firstName
      lastName
      department
      school { name }
      ratings(first: $count, after: $cursor) {
        edges {
          node {
            legacyId
            comment
            class
            date
            helpfulRating
            clarityRating
            difficultyRating
            grade
            thumbsUpTotal
            thumbsDownTotal
          }
        }
        pageInfo { hasNextPage endCursor }
      }
    }
  }
}
"""

ORDINAL = {1: "st", 2: "nd", 3: "rd"}
NAME_STOPWORDS = {"university", "college", "suny", "at", "of", "the", "state_univ"}

class NonRetryableError(RuntimeError):
    """Errors that will never succeed on retry (bad query, 4xx other than 429/403, GraphQL validation errors)."""

def gql_id(kind: str, legacy: int | str) -> str:
    return base64.b64encode(f"{kind}-{legacy}".encode()).decode()

def parse_date(raw):
    if not raw:
        return None
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(raw).strip())
    if m:
        return date(int(m[1]), int(m[2]), int(m[3]))
    t = pd.to_datetime(raw, errors="coerce")
    return None if pd.isna(t) else t.date()

def format_rmp_date(raw):
    d = parse_date(raw)
    if d is None:
        return "No Date"
    suf = "th" if 11 <= d.day <= 13 else ORDINAL.get(d.day % 10, "th")
    return d.strftime(f"%b {d.day}{suf}, %Y")

def quality_score(node: dict) -> float | None:
    h, c = node.get("helpfulRating"), node.get("clarityRating")
    vals = [v for v in (h, c) if v is not None]
    if not vals:
        return None
    return round(sum(vals) / len(vals), 1)

def make_session() -> requests.Session:
    s = requests.Session()
    retry = Retry(total=0)
    s.mount("https://", HTTPAdapter(max_retries=retry))
    s.headers.update({
        "Authorization": "Basic dGVzdDp0ZXN0",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Origin": "https://www.ratemyprofessors.com",
        "Referer": "https://www.ratemyprofessors.com/",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    })
    return s

class AdaptiveSleeper:
    def __init__(self):
        self.delay = SLEEP_BASE
        self.strikes = 0

    def ok(self):
        self.strikes = 0
        self.delay = max(SLEEP_BASE, self.delay * 0.92)
        time.sleep(self.delay + random.random() * SLEEP_JITTER)

    def fail(self, status: int | None):
        self.strikes += 1
        bump = 8 if status in {429, 403} else 3
        self.delay = min(BACKOFF_CAP, max(self.delay, SLEEP_BASE) * bump)
        wait = self.delay + random.random() * 5
        print(f"  backoff {wait:.1f}s (status={status}, strikes={self.strikes})")
        time.sleep(wait)

sleeper = AdaptiveSleeper()
session = make_session()

def log_error(msg: str):
    with ERROR_LOG.open("a", encoding="utf-8") as f:
        f.write(f"{datetime.now().isoformat()}  {msg}\n")

def gql(query: str, variables: dict, tries: int = 6) -> dict:
    payload = {"query": query, "variables": variables}
    last_err = None
    for i in range(tries):
        try:
            r = session.post(GQL_URL, json=payload, timeout=40)
            if r.status_code in {429, 403, 502, 503}:
                sleeper.fail(r.status_code)
                last_err = RuntimeError(f"HTTP {r.status_code}")
                continue
            if 400 <= r.status_code < 500:
                raise NonRetryableError(f"HTTP {r.status_code}: {r.text[:300]}")
            r.raise_for_status()
            data = r.json()
            if data.get("errors"):
                msg = str(data["errors"])
                if "rate" in msg.lower() or "throttl" in msg.lower():
                    sleeper.fail(429)
                    last_err = RuntimeError(msg)
                    continue
                raise NonRetryableError(msg)
            sleeper.ok()
            return data.get("data") or {}
        except NonRetryableError as e:
            log_error(f"gql non-retryable: {e}")
            raise
        except (requests.RequestException, ValueError, RuntimeError) as e:
            last_err = e
            sleeper.fail(None)
            log_error(f"gql try {i+1}: {e}")
    raise last_err or RuntimeError("GraphQL failed")

def load_checkpoint() -> dict:
    if CHECKPOINT.exists():
        try:
            cp = json.loads(CHECKPOINT.read_text())
            cp.setdefault("completed_teachers", [])
            cp.setdefault("completed_schools", [])
            cp.setdefault("in_progress_school", None)
            cp.setdefault("pending_teacher", None)
            return cp
        except Exception as e:
            print("Checkpoint corrupted. Reinitializing...", e)
    return {"completed_teachers": [], "completed_schools": [],
            "in_progress_school": None, "pending_teacher": None}

def save_checkpoint(cp: dict):
    tmp = CHECKPOINT.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(cp, indent=2))
    tmp.replace(CHECKPOINT)

def append_rows(rows: list[dict]):
    if not rows:
        return
    pdf = pd.DataFrame(rows, columns=SCHEMA)
    header = not OUT_CSV.exists()
    pdf.to_csv(OUT_CSV, mode="a", index=False, header=header)

def append_audit(row: dict):
    pdf = pd.DataFrame([row], columns=AUDIT_SCHEMA)
    header = not AUDIT_CSV.exists()
    pdf.to_csv(AUDIT_CSV, mode="a", index=False, header=header)

def remove_professor_rows(path: Path, pid: str) -> int:
    if not path.exists():
        return 0
    try:
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
    except pd.errors.EmptyDataError:
        return 0
    if "Professor ID" not in df.columns:
        return 0
    keep = df[df["Professor ID"] != str(pid)]
    removed = len(df) - len(keep)
    if removed:
        tmp = path.with_suffix(".csv.tmp")
        keep.to_csv(tmp, index=False)
        tmp.replace(path)
    return removed

def recover_pending(cp: dict):
    pid = cp.get("pending_teacher")
    if not pid:
        return
    n1 = remove_professor_rows(OUT_CSV, pid)
    n2 = remove_professor_rows(AUDIT_CSV, pid)
    print(f"Recovered from interrupted write: removed {n1} review rows + {n2} audit rows for professor {pid}")
    cp["pending_teacher"] = None
    save_checkpoint(cp)

def name_tokens(name: str) -> set[str]:
    return {t for t in re.findall(r"[a-z]+", (name or "").lower()) if t not in NAME_STOPWORDS}

def record_school_check(sid: int, expected: str, rmp_name: str | None) -> bool:
    if rmp_name:
        looks_ok = name_tokens(expected) <= name_tokens(rmp_name)
    else:
        looks_ok = True
    status = "OK" if looks_ok else "POSSIBLE MISMATCH"
    print(f"  school check [{status}] → expected: {expected!r} | RMP says: {rmp_name!r}")
    header = not SCHOOL_CHECK_CSV.exists()
    pd.DataFrame([{
        "School ID": sid, "Expected College": expected,
        "RMP School Name": rmp_name or "", "Status": status,
    }]).to_csv(SCHOOL_CHECK_CSV, mode="a", index=False, header=header)
    if not looks_ok:
        log_error(f"school mismatch: id={sid} expected={expected!r} rmp={rmp_name!r}")
    return looks_ok

def list_teachers(school_info: dict) -> tuple[list[dict], dict]:
    school_legacy = school_info["legacy_id"]
    teachers, cursor = [], None
    zero_rating, result_count = 0, None
    raw_edges, dupes, no_id = 0, 0, 0
    seen = set()
    school_gid = gql_id("School", school_legacy)
    while True:
        data = gql(TEACHER_SEARCH, {
            "query": {"text": "", "schoolID": school_gid, "fallback": True},
            "count": 50,
            "cursor": cursor,
        })
        block = (((data.get("newSearch") or {}).get("teachers")) or {})
        if result_count is None:
            result_count = block.get("resultCount")
        edges = block.get("edges") or []
        for e in edges:
            raw_edges += 1
            node = e.get("node") or {}

            # --- Department Filter ---
            prof_dept = node.get("department")
            if "departments" in school_info:
                if prof_dept not in school_info["departments"]:
                    continue

            lid = node.get("legacyId")
            if not lid:
                no_id += 1
                continue
            if lid in seen:
                dupes += 1
                continue
            seen.add(lid)
            if (node.get("numRatings") or 0) > 0:
                teachers.append(node)
            else:
                zero_rating += 1
        info = block.get("pageInfo") or {}
        if not info.get("hasNextPage"):
            break
        cursor = info.get("endCursor")
        if TEST_MODE and len(teachers) >= 6:
            break
    stats = {"result_count": result_count, "with_ratings": len(teachers), "zero_rating": zero_rating,
             "raw_edges": raw_edges, "dupes": dupes, "no_id": no_id}
    return teachers, stats

def ratings_in_window(teacher: dict, college: str) -> tuple[list[dict], str | None, int]:
    rows, cursor = [], None
    school_name, future_skipped = None, 0
    tid = teacher["id"] if teacher.get("id") else gql_id("Teacher", teacher["legacyId"])
    dept = (teacher.get("department") or "Unknown").replace(" department", "").strip()
    name = f"{teacher.get('firstName', '')} {teacher.get('lastName', '')}".strip() or "Unknown"

    while True:
        data = gql(RATINGS_QUERY, {"id": tid, "count": 100, "cursor": cursor})
        node = data.get("node") or {}
        if school_name is None:
            school_name = (node.get("school") or {})
        block = node.get("ratings") or {}
        edges = block.get("edges") or []
        if not edges:
            break

        for e in edges:
            n = e.get("node") or {}
            d = parse_date(n.get("date"))
            if d is not None and d > CUTOFF_END:
                future_skipped += 1
                continue

            grade = n.get("grade") or "No Grade"
            if str(grade).strip() in {"", "None", "N/A"}:
                grade = "No Grade"

            rows.append({
                "Professor ID": int(teacher["legacyId"]),
                "Professor Name": name,
                "Department": dept,
                "Course": (n.get("class") or "No Course").replace(" ", ""),
                "Quality": quality_score(n),
                "Difficulty": n.get("difficultyRating"),
                "Grade": grade,
                "Thumbs Up": int(n.get("thumbsUpTotal") or 0),
                "Thumbs Down": int(n.get("thumbsDownTotal") or 0),
                "Comment": (n.get("comment") or "").strip(),
                "Date": format_rmp_date(n.get("date")),
                "College": college,
            })

        info = block.get("pageInfo") or {}
        if not info.get("hasNextPage"):
            break
        cursor = info.get("endCursor")

    return rows, school_name, future_skipped

def print_final_summary():
    if OUT_CSV.exists():
        n = len(pd.read_csv(OUT_CSV, usecols=["Professor ID"]))
        print(f"Total rows in {OUT_CSV.name}: {n:,}")
    if AUDIT_CSV.exists():
        a = pd.read_csv(AUDIT_CSV)
        exp = int(a["Expected (numRatings)"].sum())
        col = int(a["Collected"].sum())
        short = a[a["Difference"] > 0]
        extra = int((a["Difference"] < 0).sum())
        print(f"Audit: {len(a):,} professors | RMP numRatings total={exp:,} | collected={col:,}")
        print(f"  professors with FEWER reviews than RMP lists: {len(short):,} "
              f"(missing {int(short['Difference'].sum()):,} total) | with slightly more (harmless): {extra:,}")
        print(f"  Details: {AUDIT_CSV.name} (filter Difference > 0 for real shortfalls).")

def run():
    schools = SUNY_SCHOOLS[:2] if TEST_MODE else SUNY_SCHOOLS
    cp = load_checkpoint()
    recover_pending(cp)
    done_t = set(map(str, cp.get("completed_teachers", [])))
    done_s = set(cp.get("completed_schools", []))
    print(f"End Cutoff: {CUTOFF_END} | Resume state: teachers={len(done_t)} schools={len(done_s)}")
    print(f"TEST_MODE={TEST_MODE}")

    try:
        for school in schools:
            sid, college = school["legacy_id"], school["college"]
            if str(sid) in done_s:
                print(f"skip school (done): {college}")
                continue
            print(f"\n=== {college}  (school {sid}) ===")
            teachers, stats = list_teachers(school)
            if TEST_MODE:
                teachers = teachers[:4]
            rc = stats["result_count"]
            print(f"  RMP resultCount: {rc} | with ratings: {stats['with_ratings']} "
                  f"| zero ratings: {stats['zero_rating']}")
            listed = stats["with_ratings"] + stats["zero_rating"]
            print(f"  search returned {stats['raw_edges']} entries | duplicates dropped: {stats['dupes']} "
                  f"| no id: {stats['no_id']} | unique professors: {listed}")
            if rc is not None and not TEST_MODE and listed != rc:
                if stats["raw_edges"] >= rc:
                    print(f"  note: entries returned ({stats['raw_edges']}) reach resultCount ({rc}); "
                          f"the gap is duplicates/no-id entries, so nothing looks missing")
                else:
                    print(f"  ⚠ search returned only {stats['raw_edges']} of {rc} entries "
                          f"— it stopped early or hides some professors")
                log_error(f"{college}: unique {listed}, raw {stats['raw_edges']}, resultCount {rc}")

            school_checked, school_aborted = False, False

            for i, t in enumerate(teachers, 1):
                tid = str(t["legacyId"])
                key = f"{sid}:{tid}"
                if key in done_t or tid in done_t:
                    continue
                try:
                    rows, rmp_school, future_skipped = ratings_in_window(t, college)

                    if not school_checked:
                        # Skip standard mismatch check if we are doing strict department matching on a parent ID
                        if "departments" in school:
                            school_checked = True
                        else:
                            ok = record_school_check(sid, college, rmp_school)
                            school_checked = True
                            if not ok and STOP_ON_SCHOOL_MISMATCH:
                                print(f"  ✋ skipping {college}: school ID {sid} looks like a different school. "
                                      f"Fix the ID (or set STOP_ON_SCHOOL_MISMATCH=False if this is a false alarm).")
                                school_aborted = True
                                break

                    expected = int(t.get("numRatings") or 0)
                    collected = len(rows) + future_skipped

                    cp["pending_teacher"] = tid
                    save_checkpoint(cp)
                    append_rows(rows)
                    append_audit({
                        "Professor ID": int(t["legacyId"]),
                        "Professor Name": f"{t.get('firstName', '')} {t.get('lastName', '')}".strip(),
                        "College": college,
                        "RMP School Name": rmp_school or "",
                        "Expected (numRatings)": expected,
                        "Collected": collected,
                        "Future Skipped": future_skipped,
                        "Difference": expected - collected,
                    })

                    done_t.add(key)
                    cp["completed_teachers"] = sorted(done_t)
                    cp["in_progress_school"] = college
                    cp["pending_teacher"] = None
                    save_checkpoint(cp)

                    print(f"  [{i}/{len(teachers)}] id={tid} reviews={len(rows)}")
                except KeyboardInterrupt:
                    raise
                except NonRetryableError as e:
                    log_error(f"{college} teacher {tid}: non-retryable: {e}")
                    print(f"  error teacher {tid}: {e} — skipping (not retrying)")
                except Exception as e:
                    log_error(f"{college} teacher {tid}: {e}\n{traceback.format_exc()}")
                    print(f"  error teacher {tid}: {e} — continuing")
                    sleeper.fail(None)

            if school_aborted:
                continue

            done_s.add(str(sid))
            cp["completed_schools"] = sorted(done_s)
            cp["in_progress_school"] = None
            save_checkpoint(cp)
            print(f"  school complete: {college}")

        print("\nAll schools finished.")
        print_final_summary()
    except KeyboardInterrupt:
        save_checkpoint(cp)
        print("\nInterrupted — checkpoint saved. Re-run this cell to resume.")

# Run the scraper
run()
