"""
merger.py
---------
Pure merging logic, kept separate from both file I/O and the GUI so it
can be tested/reused on its own. Everything here is plain functions
operating on lists/dicts, per the Phase 2 "File Handling + Functions"
brief.

A "conflict" happens when the SAME student (RegNo) has TWO OR MORE
DIFFERENT marks recorded for the SAME subject across the files that
were loaded (e.g. Class-A.csv says Ali got 78 in DBMS, Class-B.csv
says Ali got 85 in DBMS). If every record for a given RegNo+Subject
agrees on the marks, it isn't a conflict - it's just the same result
reported twice (duplicate rows are silently collapsed to one).

Supported resolution strategies:
    "highest"  -> keep the highest mark
    "lowest"   -> keep the lowest mark
    "average"  -> average all conflicting marks
    "latest"   -> keep the mark from the last file in the input order
                  (useful when later files represent resits/corrections)
"""

RESOLUTION_STRATEGIES = ["highest", "lowest", "average", "latest"]


def group_by_student_subject(records):
    """
    Group flat record dicts by (RegNo, Subject).

    Returns:
        dict keyed by (reg_no, subject) -> list of record dicts
        (each record dict keeps its 'Marks' and 'Source').
    Also keeps a RegNo -> Name lookup (uses the first name seen; a
    warning is produced separately if names disagree).
    """
    groups = {}
    for rec in records:
        key = (rec["RegNo"], rec["Subject"])
        groups.setdefault(key, []).append(rec)
    return groups


def find_name_mismatches(records):
    """
    Return a list of (reg_no, set_of_names) for any RegNo that appears
    under more than one spelling of Name across the input files. This
    is reported to the user but does not block the merge - the first
    name encountered is used in the output.
    """
    names_by_reg = {}
    for rec in records:
        names_by_reg.setdefault(rec["RegNo"], set()).add(rec["Name"])

    return [(reg, names) for reg, names in names_by_reg.items() if len(names) > 1]


def resolve_marks(marks_list, strategy):
    """
    Collapse a list of numeric marks down to one final mark according
    to the chosen strategy.
    """
    if strategy == "highest":
        return max(marks_list)
    if strategy == "lowest":
        return min(marks_list)
    if strategy == "average":
        return round(sum(marks_list) / len(marks_list), 2)
    if strategy == "latest":
        return marks_list[-1]
    raise ValueError(f"Unknown resolution strategy: {strategy}")


def merge_records(records, strategy="highest"):
    """
    Merge a flat list of record dicts (as produced by
    file_io.read_multiple_files) into:

        merged     -> one row per (RegNo, Subject), ready to export
        conflicts  -> details of every (RegNo, Subject) that had more
                      than one distinct mark, and how it was resolved

    strategy must be one of RESOLUTION_STRATEGIES.
    """
    if strategy not in RESOLUTION_STRATEGIES:
        raise ValueError(f"strategy must be one of {RESOLUTION_STRATEGIES}")

    groups = group_by_student_subject(records)
    merged = []
    conflicts = []

    for (reg_no, subject), group_records in groups.items():
        name = group_records[0]["Name"]
        marks_list = [r["Marks"] for r in group_records]
        sources = [r["Source"] for r in group_records]
        distinct_marks = set(marks_list)

        if len(distinct_marks) == 1:
            # All files agree (or it's a single record) - no conflict.
            final_marks = marks_list[0]
        else:
            final_marks = resolve_marks(marks_list, strategy)
            conflicts.append({
                "RegNo": reg_no,
                "Name": name,
                "Subject": subject,
                "AllMarks": marks_list,
                "AllSources": sources,
                "Resolution": strategy,
                "FinalMarks": final_marks,
            })

        merged.append({
            "RegNo": reg_no,
            "Name": name,
            "Subject": subject,
            "Marks": final_marks,
        })

    # Sort master sheet by RegNo then Subject for a clean, predictable output.
    merged.sort(key=lambda r: (r["RegNo"], r["Subject"]))
    conflicts.sort(key=lambda c: (c["RegNo"], c["Subject"]))

    return merged, conflicts


def compute_student_summary(merged_records):
    """
    Build a per-student summary: total marks, subject count, average.
    Returns a list of dicts sorted by average marks (descending),
    handy for a quick 'class overview' in the GUI.
    """
    by_student = {}
    for rec in merged_records:
        entry = by_student.setdefault(rec["RegNo"], {
            "RegNo": rec["RegNo"],
            "Name": rec["Name"],
            "SubjectCount": 0,
            "Total": 0.0,
        })
        entry["SubjectCount"] += 1
        entry["Total"] += rec["Marks"]

    summary = []
    for entry in by_student.values():
        avg = round(entry["Total"] / entry["SubjectCount"], 2) if entry["SubjectCount"] else 0
        summary.append({
            "RegNo": entry["RegNo"],
            "Name": entry["Name"],
            "SubjectCount": entry["SubjectCount"],
            "Average": avg,
        })

    summary.sort(key=lambda s: s["Average"], reverse=True)
    return summary
