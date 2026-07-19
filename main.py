"""
Grade Sheet Merger - entry point.

Real problem solved:
    A university course often has grades split across several CSV
    files (different sections, resit exams, lab vs theory marks, etc).
    This tool merges them all into one master sheet, automatically
    resolving conflicts when the same student has different marks for
    the same subject in different files.

Run with:
    python main.py
"""

from grade_merger.gui import main

if __name__ == "__main__":
    main()
