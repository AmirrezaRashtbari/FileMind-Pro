from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from datetime import datetime

from .core import (
    scan_directory, find_duplicates, build_plan, execute_plan,
    undo_moves, format_size, category_summary, export_csv
)

BG, PANEL, FG, MUTED = "#0d1320", "#171f2e", "#edf2fa", "#9aa9bd"
ACCENT, GREEN = "#75aaff", "#6bd6a3"

class FileMindApp:
    def __init__(self, root):
        self.root = root
        self.root.title("FileMind Pro — Created by Amirreza Rashtbari")
        self.root.geometry("1220x790")
        self.root.minsize(980, 650)
        self.root.configure(bg=BG)
        self.records, self.visible_records, self.completed = [], [], []
        self.duplicates = []
        self.folder = tk.StringVar()
        self.search = tk.StringVar()
        self.category = tk.StringVar(value="All categories")
        self.recursive = tk.BooleanVar(value=True)
        self.status = tk.StringVar(value="Select a folder to begin scanning.")
        self._style()
        self._build()
        self.search.trace_add("write", lambda *_: self.apply_filters())
        self.category.trace_add("write", lambda *_: self.apply_filters())

    def _style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background=PANEL, foreground=FG, fieldbackground=PANEL,
                        rowheight=30, borderwidth=0, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", background="#263348", foreground=FG, relief="flat",
                        font=("Segoe UI", 9, "bold"))
        style.map("Treeview", background=[("selected", "#30496b")], foreground=[("selected", "white")])
        style.configure("TCheckbutton", background=PANEL, foreground=FG)
        style.configure("TCombobox", fieldbackground="#101827", background="#263348", foreground=FG)
        style.configure("Horizontal.TProgressbar", troughcolor=PANEL, background=ACCENT)

    def _button(self, parent, label, command, bg="#2b3a50", fg=FG):
        return tk.Button(parent, text=label, command=command, bg=bg, fg=fg,
                         activebackground="#405574", activeforeground="white",
                         relief="flat", bd=0, padx=14, pady=9,
                         font=("Segoe UI", 9, "bold"), cursor="hand2")

    def _build(self):
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=26, pady=(22, 12))
        title = tk.Frame(header, bg=BG)
        title.pack(side="left")
        tk.Label(title, text="FileMind", bg=BG, fg=FG,
                 font=("Segoe UI", 27, "bold")).pack(anchor="w")
        tk.Label(title, text="PRO  /  LOCAL FILE INTELLIGENCE", bg=BG, fg=ACCENT,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(header, text="CREATED BY AMIRREZA RASHTBARI", bg=BG, fg=MUTED,
                 font=("Segoe UI", 9, "bold")).pack(side="right", pady=18)

        top = tk.Frame(self.root, bg=PANEL, padx=15, pady=13)
        top.pack(fill="x", padx=26, pady=7)
        tk.Label(top, text="SCAN LOCATION", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).grid(row=0, column=0, sticky="w")
        tk.Entry(top, textvariable=self.folder, bg="#0e1624", fg=FG,
                 insertbackground=FG, relief="flat", font=("Segoe UI", 10)
                 ).grid(row=1, column=0, sticky="ew", ipady=9, padx=(0, 9))
        self._button(top, "Browse", self.browse).grid(row=1, column=1, padx=4)
        ttk.Checkbutton(top, text="Include subfolders", variable=self.recursive
                        ).grid(row=1, column=2, padx=12)
        self._button(top, "Scan folder", self.scan, ACCENT, "#101827"
                     ).grid(row=1, column=3, padx=(8, 0))
        top.grid_columnconfigure(0, weight=1)

        cards = tk.Frame(self.root, bg=BG)
        cards.pack(fill="x", padx=26, pady=10)
        self.metrics = {}
        for key, label in [("files", "FILES INDEXED"), ("size", "TOTAL STORAGE"),
                           ("duplicates", "DUPLICATE GROUPS"), ("types", "FILE CATEGORIES")]:
            card = tk.Frame(cards, bg=PANEL, padx=15, pady=12)
            card.pack(side="left", fill="x", expand=True, padx=(0, 9))
            tk.Label(card, text=label, bg=PANEL, fg=MUTED,
                     font=("Segoe UI", 8, "bold")).pack(anchor="w")
            self.metrics[key] = tk.Label(card, text="—", bg=PANEL, fg=FG,
                                         font=("Segoe UI", 19, "bold"))
            self.metrics[key].pack(anchor="w", pady=(5, 0))

        toolbar = tk.Frame(self.root, bg=BG)
        toolbar.pack(fill="x", padx=26, pady=(8, 7))
        tk.Label(toolbar, text="FILE EXPLORER", bg=BG, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(side="left")
        self._button(toolbar, "Export CSV", self.export, "#26364d").pack(side="right", padx=(7, 0))
        self._button(toolbar, "Find duplicates", self.show_duplicates, "#26364d").pack(side="right", padx=7)
        self._button(toolbar, "Organize safely", self.organize, GREEN, "#102019").pack(side="right", padx=7)

        filters = tk.Frame(self.root, bg=PANEL, padx=10, pady=9)
        filters.pack(fill="x", padx=26, pady=(0, 7))
        tk.Label(filters, text="Search", bg=PANEL, fg=MUTED).pack(side="left", padx=(2, 7))
        tk.Entry(filters, textvariable=self.search, bg="#0e1624", fg=FG,
                 insertbackground=FG, relief="flat", width=28).pack(side="left", ipady=6)
        tk.Label(filters, text="Category", bg=PANEL, fg=MUTED).pack(side="left", padx=(18, 7))
        self.category_box = ttk.Combobox(filters, textvariable=self.category, state="readonly",
                                         values=["All categories"], width=18)
        self.category_box.pack(side="left", ipady=3)

        area = tk.Frame(self.root, bg=BG)
        area.pack(fill="both", expand=True, padx=26, pady=(0, 8))
        cols = ("name", "category", "extension", "size", "modified", "path")
        self.tree = ttk.Treeview(area, columns=cols, show="headings")
        for col, label, width in [
            ("name", "File name", 210), ("category", "Category", 105),
            ("extension", "Type", 75), ("size", "Size", 90),
            ("modified", "Modified", 145), ("path", "Location", 430)
        ]:
            self.tree.heading(col, text=label)
            self.tree.column(col, width=width, anchor="w")
        yscroll = ttk.Scrollbar(area, orient="vertical", command=self.tree.yview)
        xscroll = ttk.Scrollbar(area, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        area.grid_rowconfigure(0, weight=1)
        area.grid_columnconfigure(0, weight=1)
        self.tree.bind("<Double-1>", self.file_details)

        bottom = tk.Frame(self.root, bg=BG)
        bottom.pack(fill="x", padx=26, pady=(3, 18))
        self.progress = ttk.Progressbar(bottom, maximum=100, value=0)
        self.progress.pack(fill="x", pady=(0, 8))
        tk.Label(bottom, textvariable=self.status, bg=BG, fg=MUTED,
                 font=("Segoe UI", 9)).pack(side="left")
        tk.Label(bottom, text="SAFE MODE ENABLED", bg=BG, fg=GREEN,
                 font=("Segoe UI", 8, "bold")).pack(side="right")

    def browse(self):
        selected = filedialog.askdirectory(title="Choose a folder to scan")
        if selected:
            self.folder.set(selected)

    def scan(self):
        if not self.folder.get().strip():
            messagebox.showinfo("Choose a folder", "Choose a folder before scanning.")
            return
        self.status.set("Scanning files…")
        self.root.update_idletasks()
        try:
            self.records = scan_directory(self.folder.get(), self.recursive.get())
        except ValueError as exc:
            messagebox.showerror("Scan error", str(exc))
            self.status.set("Scan failed.")
            return
        self.duplicates = []
        summary = category_summary(self.records)
        self.metrics["files"].config(text=f"{len(self.records):,}")
        self.metrics["size"].config(text=format_size(sum(r.size for r in self.records)))
        self.metrics["duplicates"].config(text="Not checked")
        self.metrics["types"].config(text=str(len(summary)))
        self.category_box["values"] = ["All categories"] + sorted(summary)
        self.category.set("All categories")
        self.progress["value"] = 100
        self.apply_filters()
        self.status.set(f"Scan complete · {len(self.records):,} files found")
        self.completed = []

    def apply_filters(self):
        query = self.search.get().lower().strip()
        category = self.category.get()
        self.visible_records = [
            r for r in self.records
            if (category == "All categories" or r.category == category)
            and (not query or query in r.path.name.lower()
                 or query in str(r.path).lower() or query in r.extension)
        ]
        self.tree.delete(*self.tree.get_children())
        for r in self.visible_records:
            modified = datetime.fromtimestamp(r.modified).strftime("%Y-%m-%d %H:%M")
            self.tree.insert("", "end", values=(
                r.path.name, r.category, r.extension or "—", format_size(r.size),
                modified, str(r.path.parent)
            ))
        if self.records:
            self.status.set(f"Showing {len(self.visible_records):,} of {len(self.records):,} files")

    def show_duplicates(self):
        if not self.records:
            messagebox.showinfo("No scan data", "Scan a folder first.")
            return
        self.status.set("Comparing file fingerprints…")
        self.root.update_idletasks()
        self.duplicates = find_duplicates(self.records)
        self.metrics["duplicates"].config(text=str(len(self.duplicates)))
        if not self.duplicates:
            messagebox.showinfo("Duplicate analysis", "No exact duplicate files were found.")
        else:
            lines = []
            for index, group in enumerate(self.duplicates, 1):
                lines.append(f"GROUP {index} · {format_size(group[0].size)}")
                lines.extend(f"  {item.path}" for item in group)
                lines.append("")
            messagebox.showinfo("Exact duplicate files", "\n".join(lines[:160]))
        self.status.set(f"Duplicate analysis complete · {len(self.duplicates)} groups")

    def export(self):
        if not self.records:
            messagebox.showinfo("Nothing to export", "Scan a folder first.")
            return
        target = filedialog.asksaveasfilename(
            defaultextension=".csv", filetypes=[("CSV spreadsheet", "*.csv")],
            initialfile="filemind-report.csv"
        )
        if target:
            try:
                export_csv(self.visible_records, target)
                self.status.set(f"CSV report exported · {target}")
                messagebox.showinfo("Export complete", f"Report saved to:\n{target}")
            except OSError as exc:
                messagebox.showerror("Export failed", str(exc))

    def file_details(self, _event=None):
        selected = self.tree.selection()
        if not selected:
            return
        values = self.tree.item(selected[0], "values")
        messagebox.showinfo(
            "File details",
            f"Name: {values[0]}\nCategory: {values[1]}\nExtension: {values[2]}\n"
            f"Size: {values[3]}\nModified: {values[4]}\nLocation: {values[5]}"
        )

    def organize(self):
        if not self.records:
            messagebox.showinfo("Nothing to organize", "Scan a folder first.")
            return
        destination = filedialog.askdirectory(title="Choose destination folder")
        if not destination:
            return
        plan = build_plan(self.records, destination)
        if not plan:
            messagebox.showinfo("Already organized", "No file moves are required.")
            return
        preview = "\n".join(
            f"{op.source.name}  →  {op.destination.parent.name}/" for op in plan[:15]
        )
        if len(plan) > 15:
            preview += f"\n…and {len(plan)-15} more"
        confirmed = messagebox.askyesno(
            "Confirm organization",
            f"FileMind prepared {len(plan)} move operations.\n\n{preview}\n\n"
            "No files have moved yet. Continue?"
        )
        if not confirmed:
            self.status.set("Cancelled. No files were moved.")
            return
        try:
            self.completed = execute_plan(plan)
        except OSError as exc:
            messagebox.showerror("Organization failed", f"The operation was stopped safely:\n{exc}")
            self.status.set("Organization failed; completed moves were rolled back where possible.")
            return
        self.status.set(f"Organized {len(self.completed)} files. Use Undo to restore them.")
        self.scan()

    def undo(self):
        if not self.completed:
            messagebox.showinfo("Nothing to undo", "No organization operation to undo in this session.")
            return
        errors = undo_moves(self.completed)
        restored = len(self.completed) - len(errors)
        self.completed = []
        if errors:
            messagebox.showwarning("Undo partially completed", "\n".join(errors[:8]))
        self.scan()
        self.status.set(f"Undo finished · {restored} files restored.")

def main():
    root = tk.Tk()
    FileMindApp(root)
    root.mainloop()
