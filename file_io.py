"""
file_io.py
----------
All functions that touch the disk: reading grade CSV files and
writing the final master sheet / conflict report back out as CSV.

Expected CSV format (header row required):
    RegNo,Name,Subject,Marks

    RegNo   -> student registration number, e.g. "Mtech-PY26018"
    Name    -> student full name
    Subject -> subject / course name
    Marks   -> numeric marks (0-100)

Each input file is one "source" (e.g. one section's grade sheet, or
one exam's results). A student can legitimately appear in more than
one file (different subjects, or a resit), which is exactly why the
merge step needs conflict resolution.
"""

import csv
import os

REQUIRED_COLUMNS = ["RegNo", "Name", "Subject", "Marks"]


class GradeFileError(Exception):
    """Raised when a CSV grade file is missing, malformed, or empty."""
    pass


def read_grade_file(filepath):
    """
    Read a single CSV grade file and return a list of record dicts:
        {"RegNo": str, "Name": str, "Subject": str, "Marks": float,
         "Source": <filename>}

    Rows with missing fields or non-numeric marks are skipped and
    reported back in the returned 'skipped' list rather than crashing
    the whole import - one bad row should not ruin the merge.

    Returns:
        (records, skipped)  where skipped is a list of
        (row_number, reason) tuples.
    """
    if not os.path.isfile(filepath):
        raise GradeFileError(f"File not found: {filepath}")

    records = []
    skipped = []
    source_name = os.path.basename(filepath)

    with open(filepath, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)

        if reader.fieldnames is None:
            raise GradeFileError(f"'{source_name}' is empty or has no header row.")

        missing_cols = [c for c in REQUIRED_COLUMNS if c not in reader.fieldnames]
        if missing_cols:
            raise GradeFileError(
                f"'{source_name}' is missing required column(s): {', '.join(missing_cols)}"
            )

        for row_num, row in enumerate(reader, start=2):  # header is row 1
            reg_no = (row.get("RegNo") or "").strip()
            name = (row.get("Name") or "").strip()
            subject = (row.get("Subject") or "").strip()
            marks_raw = (row.get("Marks") or "").strip()

            if not reg_no or not name or not subject or not marks_raw:
                skipped.append((row_num, "missing field(s)"))
                continue

            try:
                marks = float(marks_raw)
            except ValueError:
                skipped.append((row_num, f"non-numeric marks '{marks_raw}'"))
                continue

            if marks < 0 or marks > 100:
                skipped.append((row_num, f"marks out of range ({marks})"))
                continue

            records.append({
                "RegNo": reg_no,
                "Name": name,
                "Subject": subject,
                "Marks": marks,
                "Source": source_name,
            })

    return records, skipped


def read_multiple_files(filepaths):
    """
    Read several grade files and combine their results.

    Returns:
        (all_records, all_skipped, file_errors)

        all_records  -> combined list of record dicts from every file
                         that loaded successfully
        all_skipped  -> list of (source_file, row_number, reason)
        file_errors  -> list of (filepath, error_message) for files
                        that could not be read at all
    """
    all_records = []
    all_skipped = []
    file_errors = []

    for path in filepaths:
        try:
            records, skipped = read_grade_file(path)
            all_records.extend(records)
            source_name = os.path.basename(path)
            for row_num, reason in skipped:
                all_skipped.append((source_name, row_num, reason))
        except GradeFileError as e:
            file_errors.append((path, str(e)))

    return all_records, all_skipped, file_errors


def write_master_sheet(filepath, merged_records):
    """
    Write the final merged records to a master CSV file.

    merged_records: list of dicts with keys RegNo, Name, Subject, Marks
    (the 'Source'/conflict bookkeeping fields are not written out -
    the master sheet should be clean and simple).
    """
    fieldnames = ["RegNo", "Name", "Subject", "Marks"]
    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for rec in merged_records:
            writer.writerow({
                "RegNo": rec["RegNo"],
                "Name": rec["Name"],
                "Subject": rec["Subject"],
                "Marks": rec["Marks"],
            })


def write_conflict_report(filepath, conflicts):
    """
    Write a human-readable conflict report as CSV.

    conflicts: list of dicts with keys
        RegNo, Name, Subject, AllMarks (list), AllSources (list),
        Resolution (str), FinalMarks (float)
    """
    fieldnames = ["RegNo", "Name", "Subject", "ConflictingMarks",
                  "Sources", "ResolutionStrategy", "FinalMarks"]
    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for c in conflicts:
            writer.writerow({
                "RegNo": c["RegNo"],
                "Name": c["Name"],
                "Subject": c["Subject"],
                "ConflictingMarks": " | ".join(str(m) for m in c["AllMarks"]),
                "Sources": " | ".join(c["AllSources"]),
                "ResolutionStrategy": c["Resolution"],
                "FinalMarks": c["FinalMarks"],
            })
