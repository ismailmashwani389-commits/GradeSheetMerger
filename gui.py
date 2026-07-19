"""
gui.py
------
Tkinter front end for the Grade Sheet Merger.

Workflow the GUI walks a user through:
    1. Add two or more CSV grade files.
    2. Pick a conflict-resolution strategy.
    3. Click "Merge Files" -> preview the master sheet + a conflict log.
    4. Export the master sheet (and, if there were conflicts, a
       conflict report) to CSV.
"""

import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from grade_merger import file_io, merger


class GradeSheetMergerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Grade Sheet Merger")
        self.root.geometry("980x640")
        self.root.minsize(860, 560)

        self.filepaths = []          # CSVs the user has added
        self.merged_records = []     # result of the last merge
        self.conflicts = []          # result of the last merge

        self._build_layout()

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------
    def _build_layout(self):
        outer = ttk.Frame(self.root, padding=12)
        outer.pack(fill="both", expand=True)

        title = ttk.Label(
            outer, text="Grade Sheet Merger",
            font=("Segoe UI", 16, "bold")
        )
        title.pack(anchor="w")
        subtitle = ttk.Label(
            outer,
            text="Merge multiple CSV grade files into one master sheet, "
                 "with automatic conflict resolution.",
            font=("Segoe UI", 9)
        )
        subtitle.pack(anchor="w", pady=(0, 10))

        # ---------- top: file list + controls ----------
        top = ttk.Frame(outer)
        top.pack(fill="x", pady=(0, 8))

        left = ttk.LabelFrame(top, text="Grade Files", padding=8)
        left.pack(side="left", fill="both", expand=True, padx=(0, 8))

        self.file_listbox = tk.Listbox(left, height=6, selectmode="extended")
        self.file_listbox.pack(fill="both", expand=True, side="left")
        scroll = ttk.Scrollbar(left, command=self.file_listbox.yview)
        scroll.pack(side="right", fill="y")
        self.file_listbox.config(yscrollcommand=scroll.set)

        file_btns = ttk.Frame(top)
        file_btns.pack(side="left", fill="y")
        ttk.Button(file_btns, text="Add File(s)...", command=self.add_files).pack(fill="x", pady=2)
        ttk.Button(file_btns, text="Remove Selected", command=self.remove_selected).pack(fill="x", pady=2)
        ttk.Button(file_btns, text="Clear All", command=self.clear_files).pack(fill="x", pady=2)

        # ---------- strategy + merge/export controls ----------
        controls = ttk.Frame(outer)
        controls.pack(fill="x", pady=(0, 8))

        ttk.Label(controls, text="Conflict resolution strategy:").pack(side="left")
        self.strategy_var = tk.StringVar(value="highest")
        strategy_box = ttk.Combobox(
            controls, textvariable=self.strategy_var,
            values=merger.RESOLUTION_STRATEGIES, state="readonly", width=12
        )
        strategy_box.pack(side="left", padx=(6, 16))

        ttk.Button(controls, text="Merge Files", command=self.merge_files).pack(side="left", padx=(0, 8))
        self.export_master_btn = ttk.Button(
            controls, text="Export Master Sheet...", command=self.export_master, state="disabled"
        )
        self.export_master_btn.pack(side="left", padx=(0, 8))
        self.export_conflicts_btn = ttk.Button(
            controls, text="Export Conflict Report...", command=self.export_conflicts, state="disabled"
        )
        self.export_conflicts_btn.pack(side="left")

        self.status_var = tk.StringVar(value="Add CSV files to begin.")
        ttk.Label(outer, textvariable=self.status_var, foreground="#1a5276").pack(anchor="w", pady=(0, 8))

        # ---------- notebook: master sheet / conflicts / summary ----------
        notebook = ttk.Notebook(outer)
        notebook.pack(fill="both", expand=True)

        # Master sheet tab
        master_tab = ttk.Frame(notebook, padding=6)
        notebook.add(master_tab, text="Master Sheet")
        self.master_tree = self._make_tree(
            master_tab, ("RegNo", "Name", "Subject", "Marks")
        )

        # Conflicts tab
        conflict_tab = ttk.Frame(notebook, padding=6)
        notebook.add(conflict_tab, text="Conflicts")
        self.conflict_tree = self._make_tree(
            conflict_tab, ("RegNo", "Name", "Subject", "All Marks", "Sources", "Final Marks")
        )

        # Summary tab
        summary_tab = ttk.Frame(notebook, padding=6)
        notebook.add(summary_tab, text="Class Summary")
        self.summary_tree = self._make_tree(
            summary_tab, ("RegNo", "Name", "Subjects", "Average")
        )

    def _make_tree(self, parent, columns):
        tree = ttk.Treeview(parent, columns=columns, show="headings", height=14)
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=140, anchor="w")
        tree.pack(fill="both", expand=True, side="left")
        scroll = ttk.Scrollbar(parent, command=tree.yview)
        scroll.pack(side="right", fill="y")
        tree.config(yscrollcommand=scroll.set)
        return tree

    # ------------------------------------------------------------------
    # File list actions
    # ------------------------------------------------------------------
    def add_files(self):
        paths = filedialog.askopenfilenames(
            title="Select grade CSV files",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        added = 0
        for p in paths:
            if p not in self.filepaths:
                self.filepaths.append(p)
                self.file_listbox.insert("end", os.path.basename(p))
                added += 1
        if added:
            self.status_var.set(f"{added} file(s) added. {len(self.filepaths)} total.")

    def remove_selected(self):
        selected = list(self.file_listbox.curselection())
        for idx in reversed(selected):
            self.file_listbox.delete(idx)
            del self.filepaths[idx]
        self.status_var.set(f"{len(self.filepaths)} file(s) remaining.")

    def clear_files(self):
        self.filepaths.clear()
        self.file_listbox.delete(0, "end")
        self.status_var.set("File list cleared. Add CSV files to begin.")

    # ------------------------------------------------------------------
    # Merge
    # ------------------------------------------------------------------
    def merge_files(self):
        if len(self.filepaths) < 2:
            messagebox.showwarning(
                "Not enough files",
                "Add at least two CSV files to merge (one file alone has nothing to merge with)."
            )
            return

        records, skipped, file_errors = file_io.read_multiple_files(self.filepaths)

        if file_errors:
            msg = "\n".join(f"- {os.path.basename(p)}: {err}" for p, err in file_errors)
            messagebox.showerror("Some files could not be read", msg)

        if not records:
            messagebox.showerror("Nothing to merge", "No valid grade records were found in the selected files.")
            return

        strategy = self.strategy_var.get()
        merged, conflicts = merger.merge_records(records, strategy=strategy)
        name_mismatches = merger.find_name_mismatches(records)
        summary = merger.compute_student_summary(merged)

        self.merged_records = merged
        self.conflicts = conflicts

        self._populate_tree(self.master_tree, [
            (r["RegNo"], r["Name"], r["Subject"], r["Marks"]) for r in merged
        ])
        self._populate_tree(self.conflict_tree, [
            (c["RegNo"], c["Name"], c["Subject"],
             ", ".join(str(m) for m in c["AllMarks"]),
             ", ".join(c["AllSources"]),
             c["FinalMarks"])
            for c in conflicts
        ])
        self._populate_tree(self.summary_tree, [
            (s["RegNo"], s["Name"], s["SubjectCount"], s["Average"]) for s in summary
        ])

        status_bits = [
            f"Merged {len(records)} records from {len(self.filepaths)} files into "
            f"{len(merged)} master rows.",
            f"{len(conflicts)} conflict(s) resolved using '{strategy}'."
        ]
        if skipped:
            status_bits.append(f"{len(skipped)} row(s) skipped (bad data) - see console.")
            for source, row_num, reason in skipped:
                print(f"Skipped {source} row {row_num}: {reason}")
        if name_mismatches:
            status_bits.append(f"{len(name_mismatches)} student(s) had inconsistent name spellings.")

        self.status_var.set(" ".join(status_bits))
        self.export_master_btn.config(state="normal")
        self.export_conflicts_btn.config(state="normal" if conflicts else "disabled")

    def _populate_tree(self, tree, rows):
        tree.delete(*tree.get_children())
        for row in rows:
            tree.insert("", "end", values=row)

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------
    def export_master(self):
        if not self.merged_records:
            return
        path = filedialog.asksaveasfilename(
            title="Save master grade sheet",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile="master_grade_sheet.csv"
        )
        if not path:
            return
        try:
            file_io.write_master_sheet(path, self.merged_records)
            messagebox.showinfo("Exported", f"Master sheet saved to:\n{path}")
        except OSError as e:
            messagebox.showerror("Export failed", str(e))

    def export_conflicts(self):
        if not self.conflicts:
            return
        path = filedialog.asksaveasfilename(
            title="Save conflict report",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile="conflict_report.csv"
        )
        if not path:
            return
        try:
            file_io.write_conflict_report(path, self.conflicts)
            messagebox.showinfo("Exported", f"Conflict report saved to:\n{path}")
        except OSError as e:
            messagebox.showerror("Export failed", str(e))


def main():
    root = tk.Tk()
    try:
        ttk.Style().theme_use("clam")
    except tk.TclError:
        pass
    app = GradeSheetMergerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
