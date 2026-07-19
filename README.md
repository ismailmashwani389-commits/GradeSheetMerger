# Grade Sheet Merger

**M-Tech Python-101L — Week 2 (Phase 2: Intermediate Python)**
**Student:** Muhammad Yaseen Sadiq (Mtech-PY26018)
**Topic:** File Handling + Functions
**GUI:** Tkinter

## Real Problem Solved

Course grades often end up scattered across several CSV files — one
per section, one per exam, or a separate resit/correction sheet. This
tool reads **all of those files at once**, merges the records into a
single master grade sheet, and **automatically resolves conflicts**
when the same student has different marks for the same subject in
different files (e.g. a resit score correcting an earlier mark).

## Features

- Add any number of CSV grade files through a file picker.
- Robust CSV reading: skips rows with missing fields, non-numeric
  marks, or out-of-range marks (0–100) instead of crashing, and
  reports exactly which rows were skipped and why.
- Merges by `(RegNo, Subject)`. If every file agrees on the marks for
  a student/subject, it's just a duplicate and passes through
  untouched — only genuine disagreements count as conflicts.
- Four selectable conflict-resolution strategies:
  - **highest** — keep the best mark
  - **lowest** — keep the worst mark
  - **average** — average all conflicting marks
  - **latest** — keep the mark from the last file added (useful when
    a later file is a resit/correction sheet)
- Flags students whose name is spelled differently across files
  (e.g. "Anees Ahmed" vs "Anees Ahmad") without blocking the merge.
- Three-tab results view: **Master Sheet**, **Conflicts**, and a
  **Class Summary** (average marks per student, sorted highest first).
- Export the master sheet and/or a detailed conflict report to CSV.

## Project Structure

```
GradeSheetMerger/
├── main.py                     # Entry point — run this
├── grade_merger/
│   ├── __init__.py
│   ├── file_io.py               # Reading CSVs, writing output CSVs
│   ├── merger.py                # Merge logic + conflict resolution
│   └── gui.py                   # Tkinter interface
├── sample_data/                 # Example CSVs to try the app with
│   ├── section_a.csv
│   ├── section_b.csv
│   └── resit_corrections.csv
└── README.md
```

The code is deliberately split into three layers so each piece can be
understood (and marked) on its own:

- `file_io.py` — only ever touches the disk.
- `merger.py` — only ever works with data already in memory (plain
  functions, no I/O, no GUI — easy to test in isolation).
- `gui.py` — only ever wires the two together and talks to the user.

## Running It

Requires Python 3.8+ (Tkinter ships with the standard Python installer
on Windows/macOS; on Linux install `python3-tk` if it's missing).

```bash
cd GradeSheetMerger
python main.py
```

## Trying It With the Sample Data

1. Click **Add File(s)...** and select all three files in
   `sample_data/` (`section_a.csv`, `section_b.csv`,
   `resit_corrections.csv`).
2. Pick a conflict-resolution strategy (try **highest** first).
3. Click **Merge Files**.
4. Check the **Master Sheet** tab for the combined results, the
   **Conflicts** tab to see exactly which students/subjects disagreed
   between files and how they were resolved, and **Class Summary**
   for per-student averages.
5. Click **Export Master Sheet...** to save the final CSV.

The sample data intentionally contains:
- A student (`Mtech-PY26001`) with two different DBMS marks across
  section files — a genuine conflict.
- A student (`Mtech-PY26018`) with **three** different DBMS marks
  across all three files.
- A resit file that corrects `Mtech-PY26005`'s Python Programming
  mark — try the **latest** strategy to see it take priority.
- A name spelled two different ways (`Anees Ahmed` / `Anees Ahmad`)
  for the same registration number, to demonstrate the name-mismatch
  warning.

## Expected CSV Format

Every input file needs this header row:

```
RegNo,Name,Subject,Marks
```

Example:

```
RegNo,Name,Subject,Marks
Mtech-PY26018,Muhammad Yaseen Sadiq,DBMS,88
Mtech-PY26018,Muhammad Yaseen Sadiq,Python Programming,91
```

## Grading Rubric Alignment

| Criteria | How it's met |
|---|---|
| Solves Real Problem (30) | Merges multi-source grade CSVs and resolves real conflicts, not just a toy demo |
| Phase 2 Concept (25) | File I/O (`csv` module, context managers) + functions (merge logic is pure, reusable functions with no side effects) |
| GUI Functionality (25) | Tkinter GUI with file dialogs, dropdown strategy selector, tabbed results, save dialogs — no crashes on bad input |
| Code Quality (15) | Split into `file_io` / `merger` / `gui` modules, docstrings throughout, clear naming |
| Testing (5) | Handles missing files, empty files, missing columns, non-numeric marks, out-of-range marks, and duplicate vs. conflicting rows |
