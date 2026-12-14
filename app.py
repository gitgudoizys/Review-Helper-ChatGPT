"""Modern desktop interface for Review Helper (standard-library Tkinter)."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import re

import review_helper_core as core

BG = "#101827"
PANEL = "#172235"
PANEL_ALT = "#1d2b40"
TEXT = "#edf2fa"
MUTED = "#9aa9bd"
ACCENT = "#7c9cff"
ACCENT_DARK = "#243b65"
BORDER = "#2b3b52"


def parse_float_list(value: str) -> list[float]:
    tokens = [token for token in re.split(r"[,;\s]+", value.strip()) if token]
    try:
        return [float(token.replace(",", ".")) for token in tokens]
    except ValueError as error:
        raise ValueError("Episode scores must be numbers separated by commas or spaces.") from error


def parse_int_list(value: str) -> list[int]:
    tokens = [token for token in re.split(r"[,;\s]+", value.strip()) if token]
    try:
        return [int(token) for token in tokens]
    except ValueError as error:
        raise ValueError("Boundaries must be whole numbers separated by commas.") from error


class ReviewHelperApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Review Helper")
        self.geometry("1480x920")
        self.minsize(1120, 720)
        self.configure(bg=BG)
        self.database_path: Path | None = None
        self.database: dict[str, list[dict[str, str]]] = {}
        self.builder_rows: list[dict[str, object]] = []
        self.builder_metadata: dict[str, object] = {}
        self.builder_selection = 0
        self.music_plan: list[core.RenameItem] = []
        self.episode_plan: list[core.RenameItem] = []
        self.current_library_title: str | None = None
        self.library_entries: list[dict[str, object]] = []
        self._configure_style()
        self._build_shell()
        default_database = Path(__file__).with_name("Anime.txt")
        if default_database.exists():
            self.load_database(default_database)
        else:
            self._set_status("Open Anime.txt to load your review archive.")
        self.show_view("Overview")

    def _configure_style(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(".", font=("Segoe UI", 10), background=BG, foreground=TEXT)
        style.configure("TFrame", background=BG)
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("Alt.TFrame", background=PANEL_ALT)
        style.configure("TLabel", background=BG, foreground=TEXT)
        style.configure("Muted.TLabel", background=BG, foreground=MUTED)
        style.configure("Panel.TLabel", background=PANEL, foreground=TEXT)
        style.configure("PanelMuted.TLabel", background=PANEL, foreground=MUTED)
        style.configure("Title.TLabel", font=("Segoe UI Semibold", 20), background=BG, foreground=TEXT)
        style.configure("Subtitle.TLabel", font=("Segoe UI", 10), background=BG, foreground=MUTED)
        style.configure("CardValue.TLabel", font=("Segoe UI Semibold", 22), background=PANEL, foreground=TEXT)
        style.configure("CardTitle.TLabel", font=("Segoe UI", 9), background=PANEL, foreground=MUTED)
        style.configure("TButton", padding=(12, 8), background=PANEL_ALT, foreground=TEXT, borderwidth=0)
        style.map("TButton", background=[("active", "#2a3b56"), ("disabled", PANEL)])
        style.configure("Accent.TButton", padding=(13, 8), background=ACCENT_DARK, foreground="#ffffff")
        style.map("Accent.TButton", background=[("active", "#34548a")])
        style.configure("Nav.TButton", padding=(15, 11), anchor="w", background=BG, foreground=MUTED)
        style.map("Nav.TButton", background=[("active", PANEL_ALT), ("pressed", PANEL_ALT)], foreground=[("active", TEXT)])
        style.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=TEXT, rowheight=29, borderwidth=0)
        style.configure("Treeview.Heading", background=PANEL_ALT, foreground=TEXT, font=("Segoe UI Semibold", 9), padding=(8, 8))
        style.map("Treeview", background=[("selected", ACCENT_DARK)], foreground=[("selected", "#ffffff")])
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", background=PANEL_ALT, foreground=MUTED, padding=(14, 8))
        style.map("TNotebook.Tab", background=[("selected", PANEL)], foreground=[("selected", TEXT)])
        style.configure("TEntry", padding=8, fieldbackground=PANEL, foreground=TEXT, insertcolor=TEXT)
        style.configure("TCombobox", padding=7, fieldbackground=PANEL, background=PANEL, foreground=TEXT)
        style.configure("TSpinbox", padding=7, fieldbackground=PANEL, foreground=TEXT)
        style.configure("TLabelframe", background=PANEL, foreground=TEXT, bordercolor=BORDER)
        style.configure("TLabelframe.Label", background=PANEL, foreground=TEXT, font=("Segoe UI Semibold", 9))

    def _build_shell(self) -> None:
        shell = ttk.Frame(self)
        shell.pack(fill="both", expand=True)
        self.sidebar = tk.Frame(shell, bg="#0c1421", width=220)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        brand = tk.Frame(self.sidebar, bg="#0c1421")
        brand.pack(fill="x", padx=20, pady=(24, 28))
        tk.Label(brand, text="REVIEW", bg="#0c1421", fg=TEXT, font=("Segoe UI Semibold", 17)).pack(anchor="w")
        tk.Label(brand, text="HELPER  /  DESKTOP", bg="#0c1421", fg=ACCENT, font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(2, 0))
        tk.Label(self.sidebar, text="WORKSPACE", bg="#0c1421", fg="#6e8098", font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=20, pady=(0, 8))
        self.nav_buttons: dict[str, ttk.Button] = {}
        for label in ("Overview", "Library", "Review Studio", "Music & Files", "Review Tools"):
            button = ttk.Button(self.sidebar, text=label, style="Nav.TButton", command=lambda name=label: self.show_view(name))
            button.pack(fill="x", padx=10, pady=2)
            self.nav_buttons[label] = button
        bottom = tk.Frame(self.sidebar, bg="#0c1421")
        bottom.pack(side="bottom", fill="x", padx=15, pady=18)
        ttk.Button(bottom, text="Open database", command=self.open_database).pack(fill="x")
        tk.Label(bottom, text="Original CLI remains available\nin TableAnimeFormatting.py", bg="#0c1421", fg="#71829a",
                 justify="left", font=("Segoe UI", 8)).pack(anchor="w", pady=(12, 0))
        main = ttk.Frame(shell)
        main.pack(side="left", fill="both", expand=True)
        top = tk.Frame(main, bg=BG, height=70)
        top.pack(fill="x", padx=28, pady=(18, 6))
        top.pack_propagate(False)
        self.heading = tk.Label(top, text="Overview", bg=BG, fg=TEXT, font=("Segoe UI Semibold", 21))
        self.heading.pack(side="left", anchor="center")
        self.database_label = tk.Label(top, text="No database loaded", bg=BG, fg=MUTED, font=("Segoe UI", 9))
        self.database_label.pack(side="right", anchor="center")
        self.content = ttk.Frame(main)
        self.content.pack(fill="both", expand=True, padx=28, pady=(4, 16))
        self.status_var = tk.StringVar(value="Ready")
        tk.Label(main, textvariable=self.status_var, anchor="w", bg="#0c1421", fg=MUTED,
                 padx=16, pady=7, font=("Segoe UI", 8)).pack(fill="x", side="bottom")

    def _set_status(self, text: str) -> None:
        self.status_var.set(text)

    def open_database(self) -> None:
        path = filedialog.askopenfilename(title="Open review database",
            filetypes=[("Text database", "*.txt"), ("All files", "*.*")],
            initialdir=str(self.database_path.parent if self.database_path else Path.home()))
        if path:
            self.load_database(Path(path))

    def load_database(self, path: Path) -> None:
        try:
            database = core.load_database(path)
        except (OSError, UnicodeError) as error:
            messagebox.showerror("Could not open database", str(error))
            return
        self.database_path = path
        self.database = database
        self.library_entries = core.library_summary(database)
        self.database_label.config(text=f"{path.name}  ·  {len(database):,} titles")
        self._set_status(f"Loaded {len(database):,} titles from {path}")
        self.show_view("Overview")

    def show_view(self, name: str) -> None:
        for child in self.content.winfo_children():
            child.destroy()
        self.heading.config(text=name)
        for key, button in self.nav_buttons.items():
            button.configure(style="Accent.TButton" if key == name else "Nav.TButton")
        builders = {"Overview": self._build_overview, "Library": self._build_library,
                    "Review Studio": self._build_studio, "Music & Files": self._build_music_files,
                    "Review Tools": self._build_review_tools}
        builders[name]()

    def _page_intro(self, title: str, subtitle: str) -> None:
        top = ttk.Frame(self.content)
        top.pack(fill="x", pady=(0, 16))
        ttk.Label(top, text=title, style="Title.TLabel").pack(anchor="w")
        ttk.Label(top, text=subtitle, style="Subtitle.TLabel").pack(anchor="w", pady=(3, 0))

    def _card(self, parent: tk.Widget, title: str, value: str, detail: str = "") -> ttk.Frame:
        card = ttk.Frame(parent, style="Panel.TFrame", padding=(17, 13))
        ttk.Label(card, text=title.upper(), style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(card, text=value, style="CardValue.TLabel").pack(anchor="w", pady=(5, 0))
        if detail:
            ttk.Label(card, text=detail, style="PanelMuted.TLabel").pack(anchor="w", pady=(2, 0))
        return card

    def _build_overview(self) -> None:
        self._page_intro("Your review archive", "A visual overview of your ratings, installments, and review history.")
        summaries = self.library_entries
        scored = [float(item["score"]) for item in summaries if item["score"] is not None]
        avg = sum(scored) / len(scored) if scored else 0
        dropped = sum(1 for item in summaries if item["status"] == "Dropped")
        total_installments = sum(int(item["installments"]) for item in summaries)
        cards = ttk.Frame(self.content)
        cards.pack(fill="x", pady=(0, 16))
        for index, data in enumerate([
            ("Titles in archive", f"{len(summaries):,}", "Unique NAME records"),
            ("Average score", f"{avg:.2f}/10" if scored else "—", f"{len(scored):,} rated titles"),
            ("Installments", f"{total_installments:,}", "Seasons, movies, OVAs"),
            ("Dropped", f"{dropped:,}", "Marked [DROPPED]"),
        ]):
            card = self._card(cards, *data)
            card.grid(row=0, column=index, sticky="nsew", padx=(0 if index == 0 else 8, 0))
            cards.columnconfigure(index, weight=1)
        chart_area = ttk.Frame(self.content)
        chart_area.pack(fill="both", expand=True)
        left = ttk.Frame(chart_area, style="Panel.TFrame", padding=16)
        left.pack(side="left", fill="both", expand=True, padx=(0, 8))
        right = ttk.Frame(chart_area, style="Panel.TFrame", padding=16)
        right.pack(side="left", fill="both", expand=True, padx=(8, 0))
        ttk.Label(left, text="Rating distribution", style="Panel.TLabel", font=("Segoe UI Semibold", 12)).pack(anchor="w")
        ttk.Label(left, text="Average scores grouped into one-point bands.", style="PanelMuted.TLabel").pack(anchor="w", pady=(2, 8))
        self.distribution_canvas = tk.Canvas(left, bg=PANEL, highlightthickness=0, height=310)
        self.distribution_canvas.pack(fill="both", expand=True)
        ttk.Label(right, text="Highest-rated titles", style="Panel.TLabel", font=("Segoe UI Semibold", 12)).pack(anchor="w")
        ttk.Label(right, text="Sorted by the Average installment score.", style="PanelMuted.TLabel").pack(anchor="w", pady=(2, 8))
        tree = self._tree(right, ("title", "score", "status"), ("Title", "Score", "Status"), (310, 90, 100))
        for item in summaries[:18]:
            tree.insert("", "end", values=(item["title"], f'{item["score"]:.2f}' if item["score"] is not None else "—", item["status"]))
        tree.bind("<Double-1>", lambda event: self._open_title_from_tree(tree))
        self.distribution_canvas.bind("<Configure>", lambda event: self._draw_distribution())
        self.after(60, self._draw_distribution)

    def _draw_distribution(self) -> None:
        canvas = getattr(self, "distribution_canvas", None)
        if not canvas or not canvas.winfo_exists():
            return
        canvas.delete("all")
        width, height = max(300, canvas.winfo_width()), max(220, canvas.winfo_height())
        scores = [float(item["score"]) for item in self.library_entries if item["score"] is not None]
        buckets = [0] * 10
        for score in scores:
            buckets[min(9, max(0, int(score)))] += 1
        margin_left, margin_bottom, margin_top = 38, 34, 15
        plot_h, plot_w = height - margin_bottom - margin_top, width - margin_left - 15
        max_count = max(buckets + [1])
        canvas.create_line(margin_left, margin_top, margin_left, height - margin_bottom, fill=BORDER)
        canvas.create_line(margin_left, height - margin_bottom, width - 10, height - margin_bottom, fill=BORDER)
        for tick in range(5):
            value = round(max_count * tick / 4)
            y = height - margin_bottom - plot_h * tick / 4
            canvas.create_text(margin_left - 9, y, text=str(value), fill=MUTED, anchor="e", font=("Segoe UI", 8))
            canvas.create_line(margin_left, y, width - 10, y, fill="#25354a")
        gap = 8
        bar_w = max(8, (plot_w - gap * 9) / 10)
        for index, count in enumerate(buckets):
            x = margin_left + index * (bar_w + gap) + gap / 2
            bar_h = (count / max_count) * (plot_h - 8)
            y = height - margin_bottom - bar_h
            canvas.create_rectangle(x, y, x + bar_w, height - margin_bottom, fill=ACCENT, outline="")
            canvas.create_text(x + bar_w / 2, height - margin_bottom + 15, text=str(index), fill=MUTED, font=("Segoe UI", 8))
            if count:
                canvas.create_text(x + bar_w / 2, y - 9, text=str(count), fill=TEXT, font=("Segoe UI", 8))
        canvas.create_text(width - 16, 8, text=f"{len(scores)} titles", fill=MUTED, anchor="ne", font=("Segoe UI", 8))

    def _tree(self, parent: tk.Widget, columns: tuple[str, ...], headings: tuple[str, ...],
              widths: tuple[int, ...]) -> ttk.Treeview:
        tree = ttk.Treeview(parent, columns=columns, show="headings", selectmode="browse")
        for column, heading, width in zip(columns, headings, widths):
            tree.heading(column, text=heading)
            tree.column(column, width=width, minwidth=60, stretch=column == columns[0], anchor="w")
        tree.pack(fill="both", expand=True)
        return tree

    def _open_title_from_tree(self, tree: ttk.Treeview) -> None:
        selection = tree.selection()
        if not selection:
            return
        title = str(tree.item(selection[0], "values")[0])
        self.show_view("Library")
        self.library_filter.delete(0, "end")
        self.library_filter.insert(0, title)
        self._filter_library()
        children = self.library_tree.get_children()
        if children:
            self.library_tree.selection_set(children[0])
            self._select_library_title()

    def _build_library(self) -> None:
        self._page_intro("Browse your archive", "Search every title and inspect each saved installment, review, and music entry.")
        search_row = ttk.Frame(self.content)
        search_row.pack(fill="x", pady=(0, 12))
        self.library_filter = ttk.Entry(search_row)
        self.library_filter.pack(side="left", fill="x", expand=True)
        self.library_filter.bind("<KeyRelease>", lambda event: self._filter_library())
        ttk.Button(search_row, text="Clear", command=lambda: (self.library_filter.delete(0, "end"), self._filter_library())).pack(side="left", padx=(8, 0))
        split = ttk.Panedwindow(self.content, orient="horizontal")
        split.pack(fill="both", expand=True)
        left = ttk.Frame(split, style="Panel.TFrame", padding=10)
        right = ttk.Frame(split, style="Panel.TFrame", padding=12)
        split.add(left, weight=3)
        split.add(right, weight=5)
        self.library_tree = self._tree(left, ("title", "score", "status", "count"),
            ("Title", "Score", "Status", "Parts"), (290, 70, 90, 55))
        self.library_tree.bind("<<TreeviewSelect>>", lambda event: self._select_library_title())
        self.library_detail_title = ttk.Label(right, text="Select a title", style="Panel.TLabel", font=("Segoe UI Semibold", 15))
        self.library_detail_title.pack(anchor="w", pady=(0, 8))
        self.installment_tree = self._tree(right, ("installment", "score", "episodes", "nine"),
            ("Installment", "Score", "Episodes", "9+ eps"), (160, 80, 80, 80))
        self.installment_tree.bind("<<TreeviewSelect>>", lambda event: self._select_installment())
        self.detail_tabs = ttk.Notebook(right)
        self.detail_tabs.pack(fill="both", expand=True, pady=(10, 0))
        self.detail_texts: dict[str, tk.Text] = {}
        for label, field in (("Review", "Review"), ("Music", "Music"), ("Arcs", "Arcs"),
                             ("Scenes", "Favourite Scenes"), ("History", "History"), ("Ratings", "Ratings")):
            frame = ttk.Frame(self.detail_tabs, style="Panel.TFrame", padding=6)
            text = self._make_text(frame, height=8)
            text.pack(fill="both", expand=True)
            self.detail_tabs.add(frame, text=label)
            self.detail_texts[field] = text
        self._filter_library()

    def _filter_library(self) -> None:
        if not hasattr(self, "library_tree") or not self.library_tree.winfo_exists():
            return
        query = self.library_filter.get().strip().casefold()
        for item in self.library_tree.get_children():
            self.library_tree.delete(item)
        matches = []
        for entry in self.library_entries:
            rows = entry["rows"]
            all_text = " ".join(str(value) for row in rows for value in row.values()).casefold()
            if not query or query in str(entry["title"]).casefold() or query in all_text:
                matches.append(entry)
        for entry in matches[:2500]:
            score = entry["score"]
            self.library_tree.insert("", "end", iid=str(entry["title"]), values=(
                entry["title"], f"{score:.2f}" if score is not None else "—", entry["status"], entry["installments"]))
        self._set_status(f"Showing {len(matches):,} matching titles.")

    def _select_library_title(self) -> None:
        selection = self.library_tree.selection()
        if not selection:
            return
        title = selection[0]
        self.current_library_title = title
        rows = self.database.get(title, [])
        self.library_detail_title.config(text=title)
        for item in self.installment_tree.get_children():
            self.installment_tree.delete(item)
        for index, row in enumerate(rows):
            score = core.parse_number(row.get("Score"))
            self.installment_tree.insert("", "end", iid=str(index), values=(
                row.get("Installment", ""), f"{score:.2f}" if score is not None else "—",
                row.get("Episodes", ""), row.get("9+ Episodes", "")))
        if rows:
            self.installment_tree.selection_set("0")
            self._select_installment()

    def _select_installment(self) -> None:
        selection = self.installment_tree.selection()
        if not selection or not self.current_library_title:
            return
        index = int(selection[0])
        rows = self.database.get(self.current_library_title, [])
        if index >= len(rows):
            return
        row = rows[index]
        for field, text in self.detail_texts.items():
            text.configure(state="normal")
            text.delete("1.0", "end")
            text.insert("1.0", row.get(field, ""))
            text.configure(state="disabled")

    def _make_text(self, parent: tk.Widget, height: int = 10, wrap: str = "word") -> tk.Text:
        return tk.Text(parent, height=height, wrap=wrap, bg="#101a2a", fg=TEXT, insertbackground=TEXT,
                       selectbackground=ACCENT_DARK, relief="flat", bd=0, padx=12, pady=10,
                       font=("Cascadia Mono", 9), undo=True)

    def _build_studio(self) -> None:
        self._page_intro("Review studio", "Turn pasted episode scores into the familiar table format, with the calculated fields visible.")
        form = ttk.Frame(self.content, style="Panel.TFrame", padding=14)
        form.pack(fill="x", pady=(0, 12))
        fields = ttk.Frame(form, style="Panel.TFrame")
        fields.pack(fill="x")
        self.studio_title = self._field(fields, "Title", 0, "e.g. Vinland Saga", 34)
        self.studio_scores = self._field(fields, "Episode scores", 1, "9.0, 8.5, 10, ...", 45)
        self.studio_boundaries = self._field(fields, "Boundaries", 2, "0, 12, 24", 18)
        self.studio_types = self._field(fields, "Installment types", 3, "Season, Season", 24)
        self.studio_overrides = self._field(fields, "Final installment scores (optional)", 4, "leave blank to use averages", 30)
        ttk.Button(form, text="Calculate and preview", style="Accent.TButton", command=self._generate_studio).pack(anchor="e", pady=(10, 0))
        self.studio_meta = ttk.Label(self.content, text="Paste scores and boundaries, then calculate.", style="Muted.TLabel")
        self.studio_meta.pack(anchor="w", pady=(0, 8))
        split = ttk.Panedwindow(self.content, orient="vertical")
        split.pack(fill="both", expand=True)
        upper = ttk.Frame(split, style="Panel.TFrame", padding=10)
        lower = ttk.Frame(split, style="Panel.TFrame", padding=10)
        split.add(upper, weight=2)
        split.add(lower, weight=3)
        self.studio_tree = self._tree(upper, ("installment", "score", "episodes", "nine", "ten"),
            ("Installment", "Score", "Episodes", "9+ episodes", "10/10"), (180, 90, 90, 130, 110))
        self.studio_tree.bind("<<TreeviewSelect>>", lambda event: self._select_studio_row())
        self.studio_edit_tabs = ttk.Notebook(lower)
        self.studio_edit_tabs.pack(fill="both", expand=True)
        self.studio_editors: dict[str, tk.Text] = {}
        for label, field in (("Review", "Review"), ("Music", "Music"), ("Arcs", "Arcs"),
                             ("Favourite scenes", "Favourite Scenes"), ("History", "History")):
            frame = ttk.Frame(self.studio_edit_tabs, style="Panel.TFrame", padding=5)
            editor = self._make_text(frame, height=7)
            editor.pack(fill="both", expand=True)
            self.studio_edit_tabs.add(frame, text=label)
            self.studio_editors[field] = editor
        buttons = ttk.Frame(lower, style="Panel.TFrame")
        buttons.pack(fill="x", pady=(8, 0))
        ttk.Button(buttons, text="Save selected fields", command=self._save_studio_fields).pack(side="left")
        ttk.Button(buttons, text="Export output.txt", command=self._export_studio).pack(side="right")
        ttk.Button(buttons, text="Append to database", style="Accent.TButton", command=self._append_studio).pack(side="right", padx=(0, 8))

    def _field(self, parent: tk.Widget, label: str, column: int, hint: str, width: int = 24) -> ttk.Entry:
        group = ttk.Frame(parent, style="Panel.TFrame")
        group.grid(row=0, column=column, sticky="nsew", padx=(0, 10))
        ttk.Label(group, text=label, style="PanelMuted.TLabel").pack(anchor="w", pady=(0, 5))
        entry = ttk.Entry(group, width=width)
        entry.pack(fill="x")
        entry.insert(0, hint)
        entry.bind("<FocusIn>", lambda event, widget=entry, placeholder=hint:
                   widget.delete(0, "end") if widget.get() == placeholder else None)
        parent.columnconfigure(column, weight=1)
        return entry

    def _generate_studio(self) -> None:
        try:
            scores = parse_float_list(self.studio_scores.get())
            boundaries = parse_int_list(self.studio_boundaries.get())
            types = [item.strip() for item in self.studio_types.get().split(",") if item.strip()]
            override_text = self.studio_overrides.get().strip()
            overrides = parse_float_list(override_text) if override_text and not override_text.startswith("leave blank") else []
            rows, metadata = core.build_review_rows(scores, boundaries, types, overrides)
        except ValueError as error:
            messagebox.showerror("Check the input", str(error))
            return
        self.builder_rows, self.builder_metadata, self.builder_selection = rows, metadata, 0
        for item in self.studio_tree.get_children():
            self.studio_tree.delete(item)
        for index, row in enumerate(rows):
            self.studio_tree.insert("", "end", iid=str(index),
                values=(row["Installment"], row["Score"], row["Episodes"], row["9+ Episodes"], row["10/10 Episodes"]))
        self.studio_tree.selection_set("0")
        self._select_studio_row()
        self.studio_meta.config(text=(
            f'{metadata["episode_count"]} episodes  ·  Episode-weighted average {metadata["weighted_average"]}/10  ·  '
            f'9+ episodes {metadata["nine_plus"]} ({metadata["nine_plus_percent"]}%)  ·  '
            f'Perfect 10s {metadata["ten"]} ({metadata["ten_percent"]}%)'))
        self._set_status("Table calculated. Select an installment to add its review, music, arcs, scenes, or history.")

    def _select_studio_row(self) -> None:
        selection = self.studio_tree.selection()
        if not selection or not self.builder_rows:
            return
        self._save_studio_fields(silent=True)
        index = int(selection[0])
        self.builder_selection = index
        row = self.builder_rows[index]
        for field, editor in self.studio_editors.items():
            editor.delete("1.0", "end")
            editor.insert("1.0", str(row.get(field, "")))

    def _save_studio_fields(self, silent: bool = False) -> None:
        if not self.builder_rows:
            return
        index = self.builder_selection
        if index >= len(self.builder_rows):
            return
        for field, editor in self.studio_editors.items():
            self.builder_rows[index][field] = editor.get("1.0", "end-1c").strip()
        if not silent:
            self._set_status(f"Saved editable fields for {self.builder_rows[index]['Installment']}.")

    def _studio_table_text(self) -> str:
        self._save_studio_fields(silent=True)
        return core.render_review_table(self.builder_rows)

    def _export_studio(self) -> None:
        if not self.builder_rows:
            messagebox.showinfo("Nothing to export", "Calculate a table first.")
            return
        path = filedialog.asksaveasfilename(title="Export review table", initialfile="output.txt",
            defaultextension=".txt", filetypes=[("Text file", "*.txt")])
        if not path:
            return
        try:
            Path(path).write_text(self._studio_table_text(), encoding="utf-8")
        except OSError as error:
            messagebox.showerror("Export failed", str(error))
            return
        self._set_status(f"Exported review table to {path}")

    def _append_studio(self) -> None:
        if not self.builder_rows:
            messagebox.showinfo("Nothing to append", "Calculate a table first.")
            return
        title = self.studio_title.get().strip()
        if not title or title.startswith("e.g."):
            messagebox.showerror("Title required", "Enter the title for this review.")
            return
        target = self.database_path
        if target is None:
            path = filedialog.asksaveasfilename(title="Choose database file", initialfile="Anime.txt",
                defaultextension=".txt", filetypes=[("Text database", "*.txt")])
            if not path:
                return
            target = Path(path)
            self.database_path = target
        average = self.builder_rows[-1].get("Score", "0/10")
        block = f"\n\nNAME: {title}\nRATING: {average}\n{self._studio_table_text()}\n"
        try:
            with target.open("a", encoding="utf-8", newline="\n") as file:
                file.write(block)
            self.load_database(target)
        except OSError as error:
            messagebox.showerror("Database update failed", str(error))
            return
        self._set_status(f"Added {title} to {target.name}.")

    def _build_music_files(self) -> None:
        self._page_intro("Music and file utilities", "Unicode-safe OST formatting and preview-first media renaming.")
        notebook = ttk.Notebook(self.content)
        notebook.pack(fill="both", expand=True)
        formatter = ttk.Frame(notebook, style="Panel.TFrame", padding=14)
        music_rename = ttk.Frame(notebook, style="Panel.TFrame", padding=14)
        episode_rename = ttk.Frame(notebook, style="Panel.TFrame", padding=14)
        notebook.add(formatter, text="OST formatter")
        notebook.add(music_rename, text="Music file renamer")
        notebook.add(episode_rename, text="Episode file renamer")
        self._build_ost_formatter(formatter)
        self._build_music_renamer(music_rename)
        self._build_episode_renamer(episode_rename)

    def _build_ost_formatter(self, parent: ttk.Frame) -> None:
        top = ttk.Frame(parent, style="Panel.TFrame")
        top.pack(fill="x")
        ttk.Label(top, text="Source format", style="PanelMuted.TLabel").pack(side="left")
        self.ost_platform = ttk.Combobox(top, state="readonly", values=("YouTube", "Spotify", "Fandom"), width=14)
        self.ost_platform.set("YouTube")
        self.ost_platform.pack(side="left", padx=(8, 18))
        ttk.Label(top, text="Remove words (comma-separated)", style="PanelMuted.TLabel").pack(side="left")
        self.ost_remove = ttk.Entry(top, width=35)
        self.ost_remove.pack(side="left", padx=(8, 12))
        self.ost_strip_numbers = tk.BooleanVar(value=False)
        ttk.Checkbutton(top, text="Strip leading track numbers", variable=self.ost_strip_numbers).pack(side="left")
        columns = ttk.Panedwindow(parent, orient="horizontal")
        columns.pack(fill="both", expand=True, pady=12)
        input_frame = ttk.Frame(columns, style="Panel.TFrame")
        output_frame = ttk.Frame(columns, style="Panel.TFrame")
        columns.add(input_frame, weight=1)
        columns.add(output_frame, weight=1)
        ttk.Label(input_frame, text="Paste track details, ---, then ratings", style="Panel.TLabel").pack(anchor="w", pady=(0, 6))
        self.ost_input = self._make_text(input_frame)
        self.ost_input.pack(fill="both", expand=True)
        ttk.Label(output_frame, text="Formatted OST entries (ratings ≥ 7.0)", style="Panel.TLabel").pack(anchor="w", pady=(0, 6))
        self.ost_output = self._make_text(output_frame)
        self.ost_output.pack(fill="both", expand=True)
        buttons = ttk.Frame(parent, style="Panel.TFrame")
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Format tracks", style="Accent.TButton", command=self._format_music).pack(side="left")
        ttk.Button(buttons, text="Load listexample.txt", command=self._load_music_example).pack(side="left", padx=8)
        ttk.Button(buttons, text="Copy output", command=lambda: self._copy_text(self.ost_output)).pack(side="left")

    def _load_music_example(self) -> None:
        path = Path(__file__).with_name("listexample.txt")
        if not path.exists():
            messagebox.showwarning("Example not found", "listexample.txt is not beside app.py.")
            return
        self.ost_input.delete("1.0", "end")
        self.ost_input.insert("1.0", path.read_text(encoding="utf-8-sig"))
        self._set_status("Loaded listexample.txt. Choose YouTube format and click Format tracks.")

    def _format_music(self) -> None:
        try:
            tracks, warnings = core.parse_music_list(self.ost_input.get("1.0", "end-1c"),
                self.ost_platform.get(), [word.strip() for word in self.ost_remove.get().split(",")],
                self.ost_strip_numbers.get())
        except ValueError as error:
            messagebox.showerror("Could not format music list", str(error))
            return
        lines = []
        for track in tracks:
            lines.append(f"OST {track.number} : {track.title} - {track.rating}/10")
            if track.artist:
                lines.append(f"    Artist: {track.artist}")
        if warnings:
            lines.extend(["", "Warnings:"] + [f"• {warning}" for warning in warnings])
        self.ost_output.delete("1.0", "end")
        self.ost_output.insert("1.0", "\n".join(lines) if lines else "No tracks with a rating of 7.0 or higher.")
        self._set_status(f"Formatted {len(tracks)} qualifying tracks; {len(warnings)} warning(s).")

    def _build_music_renamer(self, parent: ttk.Frame) -> None:
        self.music_folder = self._folder_row(parent, "Music folder")
        line = ttk.Frame(parent, style="Panel.TFrame")
        line.pack(fill="x", pady=(8, 8))
        ttk.Label(line, text="Mode", style="PanelMuted.TLabel").pack(side="left")
        self.music_mode = ttk.Combobox(line, state="readonly", values=("Solo Mission", "Co-op Replay"), width=18)
        self.music_mode.set("Solo Mission")
        self.music_mode.pack(side="left", padx=8)
        ttk.Label(line, text="Paste OST list entries below.", style="PanelMuted.TLabel").pack(side="left", padx=10)
        self.music_list = self._make_text(parent, height=8)
        self.music_list.pack(fill="both", expand=True)
        self.music_plan_tree = self._tree(parent, ("source", "destination", "status"),
            ("Current filename", "New filename", "Status"), (330, 440, 170))
        buttons = ttk.Frame(parent, style="Panel.TFrame")
        buttons.pack(fill="x", pady=(8, 0))
        ttk.Button(buttons, text="Preview rename plan", style="Accent.TButton", command=self._preview_music_renames).pack(side="left")
        ttk.Button(buttons, text="Apply safe renames", command=lambda: self._apply_plan("music")).pack(side="right")

    def _folder_row(self, parent: ttk.Frame, label: str) -> ttk.Entry:
        row = ttk.Frame(parent, style="Panel.TFrame")
        row.pack(fill="x")
        ttk.Label(row, text=label, style="PanelMuted.TLabel").pack(side="left")
        entry = ttk.Entry(row)
        entry.pack(side="left", fill="x", expand=True, padx=10)
        ttk.Button(row, text="Browse…", command=lambda target=entry: self._browse_folder(target)).pack(side="left")
        return entry

    def _browse_folder(self, entry: ttk.Entry) -> None:
        path = filedialog.askdirectory(title="Choose folder")
        if path:
            entry.delete(0, "end")
            entry.insert(0, path)

    def _preview_music_renames(self) -> None:
        try:
            self.music_plan, warnings = core.music_renames(
                self.music_folder.get().strip(), self.music_list.get("1.0", "end-1c"), self.music_mode.get())
        except (ValueError, OSError) as error:
            messagebox.showerror("Cannot build rename plan", str(error))
            return
        self._fill_plan_tree(self.music_plan_tree, self.music_plan)
        if warnings:
            messagebox.showwarning("Rename plan warnings", "\n".join(warnings))
        self._set_status(f"Previewed {len(self.music_plan)} music file(s). Nothing has been renamed yet.")

    def _build_episode_renamer(self, parent: ttk.Frame) -> None:
        self.episode_folder = self._folder_row(parent, "Episode folder")
        fields = ttk.Frame(parent, style="Panel.TFrame")
        fields.pack(fill="x", pady=10)
        ttk.Label(fields, text="Show name", style="PanelMuted.TLabel").grid(row=0, column=0, sticky="w")
        self.episode_show = ttk.Entry(fields, width=30)
        self.episode_show.grid(row=1, column=0, padx=(0, 14), sticky="ew")
        ttk.Label(fields, text="Season", style="PanelMuted.TLabel").grid(row=0, column=1, sticky="w")
        self.episode_season = ttk.Spinbox(fields, from_=1, to=99, width=8)
        self.episode_season.set("1")
        self.episode_season.grid(row=1, column=1, padx=(0, 14), sticky="w")
        ttk.Label(fields, text="Subtitle language", style="PanelMuted.TLabel").grid(row=0, column=2, sticky="w")
        self.episode_language = ttk.Entry(fields, width=18)
        self.episode_language.grid(row=1, column=2, padx=(0, 14), sticky="ew")
        ttk.Label(fields, text="Naming style", style="PanelMuted.TLabel").grid(row=0, column=3, sticky="w")
        self.episode_style = ttk.Combobox(fields, state="readonly", values=("Show [1x01]", "Sequential ShowS1E1"), width=22)
        self.episode_style.set("Show [1x01]")
        self.episode_style.grid(row=1, column=3, sticky="w")
        for column in range(4):
            fields.columnconfigure(column, weight=1)
        self.episode_plan_tree = self._tree(parent, ("source", "destination", "status"),
            ("Current filename", "New filename", "Status"), (330, 440, 170))
        buttons = ttk.Frame(parent, style="Panel.TFrame")
        buttons.pack(fill="x", pady=(8, 0))
        ttk.Button(buttons, text="Preview rename plan", style="Accent.TButton", command=self._preview_episode_renames).pack(side="left")
        ttk.Button(buttons, text="Apply safe renames", command=lambda: self._apply_plan("episode")).pack(side="right")

    def _fill_plan_tree(self, tree: ttk.Treeview, plan: list[core.RenameItem]) -> None:
        for item in tree.get_children():
            tree.delete(item)
        for index, item in enumerate(plan):
            tree.insert("", "end", iid=str(index), values=(item.source.name, item.destination.name, item.status))

    def _preview_episode_renames(self) -> None:
        try:
            self.episode_plan = core.episode_renames(self.episode_folder.get().strip(),
                self.episode_show.get().strip(), int(self.episode_season.get()),
                self.episode_language.get().strip(), self.episode_style.get())
        except (ValueError, OSError, tk.TclError) as error:
            messagebox.showerror("Cannot build rename plan", str(error))
            return
        self._fill_plan_tree(self.episode_plan_tree, self.episode_plan)
        self._set_status(f"Previewed {len(self.episode_plan)} episode/subtitle file(s). Nothing has been renamed yet.")

    def _apply_plan(self, which: str) -> None:
        plan = self.music_plan if which == "music" else self.episode_plan
        if not plan:
            messagebox.showinfo("No rename plan", "Preview the rename plan first.")
            return
        ready = sum(1 for item in plan if item.status == "Ready")
        if ready == 0:
            messagebox.showinfo("No safe changes", "There are no conflict-free file renames to apply.")
            return
        if not messagebox.askyesno("Confirm file renaming", f"Apply {ready} rename(s)? Existing files will not be overwritten."):
            return
        try:
            count, changes = core.apply_rename_plan(plan)
        except (OSError, FileExistsError) as error:
            messagebox.showerror("Rename operation failed", str(error))
            return
        if which == "music":
            self.music_plan = []
            self._fill_plan_tree(self.music_plan_tree, [])
        else:
            self.episode_plan = []
            self._fill_plan_tree(self.episode_plan_tree, [])
        self._set_status(f"Renamed {count} file(s).")
        messagebox.showinfo("Rename complete", "\n".join(changes[:30]) + (f"\n…and {len(changes) - 30} more." if len(changes) > 30 else ""))

    def _build_review_tools(self) -> None:
        self._page_intro("Review tools", "Generate review prompts, analyze episode tags and arcs, and compare review scores.")
        tabs = ttk.Notebook(self.content)
        tabs.pack(fill="both", expand=True)
        template = ttk.Frame(tabs, style="Panel.TFrame", padding=14)
        tags = ttk.Frame(tabs, style="Panel.TFrame", padding=14)
        compare = ttk.Frame(tabs, style="Panel.TFrame", padding=14)
        history = ttk.Frame(tabs, style="Panel.TFrame", padding=14)
        scenes = ttk.Frame(tabs, style="Panel.TFrame", padding=14)
        tabs.add(template, text="Template generator")
        tabs.add(tags, text="Episode tags & MVPs")
        tabs.add(compare, text="Review comparison")
        tabs.add(history, text="Watch history")
        tabs.add(scenes, text="Scene formatter")
        self._build_template_tool(template)
        self._build_tags_tool(tags)
        self._build_compare_tool(compare)
        self._build_history_tool(history)
        self._build_scene_tool(scenes)

    def _build_template_tool(self, parent: ttk.Frame) -> None:
        row = ttk.Frame(parent, style="Panel.TFrame")
        row.pack(fill="x")
        ttk.Label(row, text="Start episode", style="PanelMuted.TLabel").pack(side="left")
        self.template_start = ttk.Spinbox(row, from_=1, to=9999, width=9)
        self.template_start.set("1")
        self.template_start.pack(side="left", padx=(8, 18))
        ttk.Label(row, text="Number of episodes", style="PanelMuted.TLabel").pack(side="left")
        self.template_count = ttk.Spinbox(row, from_=1, to=9999, width=9)
        self.template_count.set("12")
        self.template_count.pack(side="left", padx=8)
        ttk.Button(row, text="Generate template", style="Accent.TButton", command=self._generate_template).pack(side="left", padx=12)
        self.template_output = self._make_text(parent)
        self.template_output.pack(fill="both", expand=True, pady=12)
        ttk.Button(parent, text="Copy template", command=lambda: self._copy_text(self.template_output)).pack(anchor="e")

    def _generate_template(self) -> None:
        try:
            start, count = int(self.template_start.get()), int(self.template_count.get())
            if start < 1 or count < 1:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid range", "Start episode and episode count must be positive whole numbers.")
            return
        self.template_output.delete("1.0", "end")
        self.template_output.insert("1.0", core.review_template(start, count))

    def _build_tags_tool(self, parent: ttk.Frame) -> None:
        columns = ttk.Panedwindow(parent, orient="horizontal")
        columns.pack(fill="both", expand=True)
        left = ttk.Frame(columns, style="Panel.TFrame")
        right = ttk.Frame(columns, style="Panel.TFrame")
        columns.add(left, weight=2)
        columns.add(right, weight=1)
        ttk.Label(left, text="Paste aspsN / mvpN lines", style="PanelMuted.TLabel").pack(anchor="w", pady=(0, 5))
        self.tag_input = self._make_text(left)
        self.tag_input.pack(fill="both", expand=True)
        ttk.Button(left, text="Analyze tags", style="Accent.TButton", command=self._analyze_tags).pack(anchor="e", pady=(8, 0))
        ttk.Label(right, text="Analysis", style="PanelMuted.TLabel").pack(anchor="w", pady=(0, 5))
        self.tag_output = self._make_text(right)
        self.tag_output.pack(fill="both", expand=True)
        arc_controls = ttk.Frame(right, style="Panel.TFrame")
        arc_controls.pack(fill="x", pady=(8, 0))
        ttk.Label(arc_controls, text="Arc range (inclusive)", style="PanelMuted.TLabel").pack(side="left")
        self.arc_start = ttk.Entry(arc_controls, width=5)
        self.arc_start.insert(0, "1")
        self.arc_start.pack(side="left", padx=(7, 3))
        self.arc_end = ttk.Entry(arc_controls, width=5)
        self.arc_end.insert(0, "12")
        self.arc_end.pack(side="left", padx=3)
        ttk.Button(arc_controls, text="Show MVPs", command=self._show_arc_mvps).pack(side="left", padx=(5, 0))

    def _analyze_tags(self) -> None:
        source = self.tag_input.get("1.0", "end-1c")
        episodes, mvps = core.parse_episode_tags(source)
        category_totals = {category: [0, 0] for category in core.SHORT_CATEGORIES}
        for values in episodes.values():
            for category, (plus, minus) in values.items():
                category_totals[category][0] += plus
                category_totals[category][1] += minus
        lines = [f"Episodes with tags: {len(episodes)}", "", "Category totals (+ / -):"]
        lines.extend(f"  {category:>6}: {counts[0]} / {counts[1]}" for category, counts in category_totals.items())
        lines.extend(["", "Most-mentioned MVPs (all pasted episodes):"])
        lines.extend(f"  {name}: {count}" for name, count in mvps.most_common(20))
        self.tag_output.delete("1.0", "end")
        self.tag_output.insert("1.0", "\n".join(lines))

    def _show_arc_mvps(self) -> None:
        try:
            start, end = int(self.arc_start.get()), int(self.arc_end.get())
            results = core.arc_mvp_summary(self.tag_input.get("1.0", "end-1c"), start, end)
        except ValueError as error:
            messagebox.showerror("Invalid episode range", str(error))
            return
        lines = [f"MVPs for episodes {start}–{end}:"]
        lines.extend(f"  {name}: {count}" for name, count in results)
        if not results:
            lines.append("No MVP entries in this range.")
        self.tag_output.insert("end", "\n\n" + "\n".join(lines))

    def _build_compare_tool(self, parent: ttk.Frame) -> None:
        row = ttk.Frame(parent, style="Panel.TFrame")
        row.pack(fill="x")
        ttk.Label(row, text="Title", style="PanelMuted.TLabel").pack(side="left")
        self.compare_title = ttk.Combobox(row, state="readonly", width=48, values=sorted(self.database.keys()))
        self.compare_title.pack(side="left", padx=8)
        ttk.Label(row, text="Comparison tolerance", style="PanelMuted.TLabel").pack(side="left", padx=(12, 4))
        self.compare_tolerance = ttk.Spinbox(row, from_=0, to=10, increment=0.5, width=6)
        self.compare_tolerance.set("1.0")
        self.compare_tolerance.pack(side="left")
        ttk.Button(row, text="Compare", style="Accent.TButton", command=self._compare_reviews).pack(side="left", padx=10)
        panes = ttk.Panedwindow(parent, orient="horizontal")
        panes.pack(fill="both", expand=True, pady=12)
        old = ttk.Frame(panes, style="Panel.TFrame")
        new = ttk.Frame(panes, style="Panel.TFrame")
        panes.add(old, weight=1)
        panes.add(new, weight=1)
        ttk.Label(old, text="Stored Average Review", style="PanelMuted.TLabel").pack(anchor="w", pady=(0, 5))
        self.compare_old = self._make_text(old)
        self.compare_old.pack(fill="both", expand=True)
        ttk.Label(new, text="New review", style="PanelMuted.TLabel").pack(anchor="w", pady=(0, 5))
        self.compare_new = self._make_text(new)
        self.compare_new.pack(fill="both", expand=True)
        self.compare_result = self._make_text(parent, height=7)
        self.compare_result.pack(fill="x")

    def _compare_reviews(self) -> None:
        title = self.compare_title.get()
        rows = self.database.get(title, [])
        old = next((row.get("Review", "") for row in rows if row.get("Installment", "").casefold() == "average"), "")
        if not old:
            messagebox.showwarning("No stored review", "This title has no Average Review field.")
            return
        self.compare_old.delete("1.0", "end")
        self.compare_old.insert("1.0", old)
        try:
            tolerance = float(self.compare_tolerance.get())
            differences = core.compare_review_categories(old, self.compare_new.get("1.0", "end-1c"), tolerance)
        except ValueError as error:
            messagebox.showerror("Invalid comparison", str(error))
            return
        lines = ["Section | Category | Stored | New | Change", "-" * 58]
        for item in differences:
            lines.append(f'{item["section"]} | {item["category"]} | {item["old"]:.2f} | {item["new"]:.2f} | {item["delta"]:+.2f}')
        if not differences:
            lines.append("No matching category scores within the selected tolerance.")
        self.compare_result.delete("1.0", "end")
        self.compare_result.insert("1.0", "\n".join(lines))

    def _build_history_tool(self, parent: ttk.Frame) -> None:
        self._page_intro("Watch history calculator", "Recreate bingeability and time-weighted rewatchability calculations.")
        fields = ttk.Frame(parent, style="Panel.TFrame")
        fields.pack(fill="x")
        ttk.Label(fields, text="Current rating", style="PanelMuted.TLabel").grid(row=0, column=0, sticky="w")
        self.history_current = ttk.Entry(fields, width=14)
        self.history_current.grid(row=1, column=0, padx=(0, 16), sticky="ew")
        ttk.Label(fields, text="Episodes", style="PanelMuted.TLabel").grid(row=0, column=1, sticky="w")
        self.history_episodes = ttk.Entry(fields, width=14)
        self.history_episodes.grid(row=1, column=1, padx=(0, 16), sticky="ew")
        ttk.Label(fields, text="Start date (DD/MM/YYYY)", style="PanelMuted.TLabel").grid(row=0, column=2, sticky="w")
        self.history_start = ttk.Entry(fields, width=20)
        self.history_start.grid(row=1, column=2, padx=(0, 16), sticky="ew")
        ttk.Label(fields, text="End date (DD/MM/YYYY)", style="PanelMuted.TLabel").grid(row=0, column=3, sticky="w")
        self.history_end = ttk.Entry(fields, width=20)
        self.history_end.grid(row=1, column=3, sticky="ew")
        for column in range(4):
            fields.columnconfigure(column, weight=1)
        ttk.Label(parent, text="Prior watches, one per line: rating, DD/MM/YYYY", style="PanelMuted.TLabel").pack(anchor="w", pady=(16, 5))
        self.history_watches = self._make_text(parent, height=8)
        self.history_watches.pack(fill="both", expand=True)
        ttk.Button(parent, text="Calculate history", style="Accent.TButton", command=self._calculate_history).pack(anchor="e", pady=8)
        self.history_output = self._make_text(parent, height=5)
        self.history_output.pack(fill="x")

    def _calculate_history(self) -> None:
        try:
            current = float(self.history_current.get())
            episode_count = int(self.history_episodes.get())
            days = core.calc_days(self.history_start.get().strip(), self.history_end.get().strip())
            if episode_count <= 0:
                raise ValueError("Episode count must be positive.")
            watches = []
            for line in self.history_watches.get("1.0", "end-1c").splitlines():
                if not line.strip():
                    continue
                score, date = [part.strip() for part in line.split(",", 1)]
                watches.append((float(score), date))
            binge_factor = episode_count / days
            if watches:
                factor, label = core.calculate_rewatchability(current, self.history_end.get().strip(), watches)
                rewatch = f"{label} [{factor:.2f}]"
            else:
                rewatch = "Rewatchability: Unknown"
            output = f"{rewatch}\n{core.bingeability(binge_factor)} ({binge_factor:.2f} episodes per day)\nDays spent: {days}"
        except (ValueError, TypeError) as error:
            messagebox.showerror("Invalid watch history", str(error))
            return
        self.history_output.delete("1.0", "end")
        self.history_output.insert("1.0", output)

    def _build_scene_tool(self, parent: ttk.Frame) -> None:
        ttk.Label(parent, text="Title", style="PanelMuted.TLabel").pack(anchor="w")
        self.scene_title = ttk.Entry(parent)
        self.scene_title.pack(fill="x", pady=(4, 12))
        ttk.Label(parent, text="Scene shorthand (comma-separated): s1e1 - 13:47 {X}, s1e6 - 54:22 {A+}, ova1e1 - 02:10 {B}", style="PanelMuted.TLabel").pack(anchor="w")
        self.scene_input = self._make_text(parent, height=7)
        self.scene_input.pack(fill="x", pady=(4, 8))
        ttk.Button(parent, text="Format scenes", style="Accent.TButton", command=self._format_scenes).pack(anchor="e")
        panes = ttk.Panedwindow(parent, orient="horizontal")
        panes.pack(fill="both", expand=True, pady=(10, 0))
        full = ttk.Frame(panes, style="Panel.TFrame")
        grouped = ttk.Frame(panes, style="Panel.TFrame")
        panes.add(full, weight=1)
        panes.add(grouped, weight=1)
        ttk.Label(full, text="Readable scene list (X grades omitted)", style="PanelMuted.TLabel").pack(anchor="w", pady=(0, 5))
        self.scene_output = self._make_text(full)
        self.scene_output.pack(fill="both", expand=True)
        ttk.Label(grouped, text="Installment values for the database table", style="PanelMuted.TLabel").pack(anchor="w", pady=(0, 5))
        self.scene_grouped = self._make_text(grouped)
        self.scene_grouped.pack(fill="both", expand=True)
        ttk.Button(parent, text="Copy grouped values", command=lambda: self._copy_text(self.scene_grouped)).pack(anchor="e", pady=(8, 0))

    def _format_scenes(self) -> None:
        try:
            full, grouped, overall = core.format_favourite_scenes(
                self.scene_title.get().strip(), self.scene_input.get("1.0", "end-1c"))
        except ValueError as error:
            messagebox.showerror("Could not format scenes", str(error))
            return
        self.scene_output.delete("1.0", "end")
        self.scene_output.insert("1.0", full or "No scenes to display (all entries may have an X grade).")
        self.scene_grouped.delete("1.0", "end")
        lines = [f"{installment}: {value}" for installment, value in grouped.items()]
        lines.append(f"\nOverall Favourite Scenes: {overall}")
        self.scene_grouped.insert("1.0", "\n".join(lines))

    def _copy_text(self, widget: tk.Text) -> None:
        self.clipboard_clear()
        self.clipboard_append(widget.get("1.0", "end-1c"))
        self._set_status("Copied text to clipboard.")


if __name__ == "__main__":
    app = ReviewHelperApp()
    app.mainloop()
