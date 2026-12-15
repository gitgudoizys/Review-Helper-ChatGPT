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
        self.current_view: str | None = None
        self.studio_inputs: dict[str, str] = {}
        self.studio_tag_text = ""
        self.studio_scene_state: dict[str, str] = {"title": "", "input": ""}
        self.studio_watch_states: dict[str, dict[str, str]] = {}
        self.builder_boundaries: list[int] = []
        self.builder_installment_types: list[str] = []
        self.builder_arcs: dict[str, list[dict[str, object]]] = {}
        self.builder_music_total_tracks = ""
        self.builder_music_composers = ""
        self.live_analysis_window: tk.Toplevel | None = None
        self.live_analysis_notebook: ttk.Notebook | None = None
        self.live_analysis_aspects_page: ttk.Frame | None = None
        self._studio_loaded_row_index: int | None = None
        self._analysis_after_id = None
        self._studio_loading = False
        self._history_state_loaded = False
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
        navigation = (
            ("Overview", 0),
            ("Review Studio", 0),
            ("Music & Files", 0),
            ("Review Tools", 0),
            ("Library", 1),
        )
        for label, depth in navigation:
            display_label = "Browse Your Archive" if label == "Library" else label
            button = ttk.Button(
                self.sidebar, text=display_label, style="Nav.TButton",
                command=lambda name=label: self.show_view(name),
            )
            button.pack(fill="x", padx=(23 if depth else 10), pady=2)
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
        if self.current_view == "Review Studio":
            self._capture_studio_ui()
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
        if self.current_view == "Review Studio":
            self._capture_studio_ui()
            if self._analysis_after_id is not None:
                try:
                    self.after_cancel(self._analysis_after_id)
                except tk.TclError:
                    pass
                self._analysis_after_id = None
        if name != "Review Studio" and getattr(self, "live_analysis_window", None) is not None:
            self._close_live_analysis()
        self.current_view = name
        for child in self.content.winfo_children():
            child.destroy()
        self.heading.config(text="Browse Your Archive" if name == "Library" else name)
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
        container = ttk.Frame(parent, style="Panel.TFrame")
        container.pack(fill="both", expand=True)
        tree = ttk.Treeview(container, columns=columns, show="headings", selectmode="browse")
        for column, heading, width in zip(columns, headings, widths):
            tree.heading(column, text=heading)
            tree.column(column, width=width, minwidth=60, stretch=column == columns[0], anchor="w")
        vertical = ttk.Scrollbar(container, orient="vertical", command=tree.yview)
        horizontal = ttk.Scrollbar(container, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        tree.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        container.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)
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
        self._page_intro(
            "Browse Your Archive",
            "Search the archive, then switch between a title's installments without scrolling through a second table.",
        )
        search_row = ttk.Frame(self.content)
        search_row.pack(fill="x", pady=(0, 12))
        self.library_filter = ttk.Entry(search_row)
        self.library_filter.pack(side="left", fill="x", expand=True)
        self.library_filter.bind("<KeyRelease>", lambda event: self._filter_library())
        ttk.Button(
            search_row, text="Clear",
            command=lambda: (self.library_filter.delete(0, "end"), self._filter_library()),
        ).pack(side="left", padx=(8, 0))

        split = ttk.Panedwindow(self.content, orient="horizontal")
        split.pack(fill="both", expand=True)
        left = ttk.Frame(split, style="Panel.TFrame", padding=10)
        right = ttk.Frame(split, style="Panel.TFrame", padding=12)
        split.add(left, weight=3)
        split.add(right, weight=5)

        self.library_tree = self._tree(
            left, ("title", "score", "status", "count"),
            ("Title", "Score", "Status", "Parts"), (290, 70, 90, 55),
        )
        self.library_tree.bind("<<TreeviewSelect>>", lambda event: self._select_library_title())
        self.library_detail_title = ttk.Label(
            right, text="Select a title", style="Panel.TLabel",
            font=("Segoe UI Semibold", 15),
        )
        self.library_detail_title.pack(anchor="w", pady=(0, 8))

        installment_row = ttk.Frame(right, style="Panel.TFrame")
        installment_row.pack(fill="x")
        ttk.Label(installment_row, text="Installment", style="PanelMuted.TLabel").pack(side="left")
        self.installment_selector = ttk.Combobox(installment_row, state="readonly", width=34)
        self.installment_selector.pack(side="left", padx=(8, 12))
        self.installment_selector.bind("<<ComboboxSelected>>", self._select_installment)
        self.installment_detail_meta = ttk.Label(
            installment_row, text="", style="PanelMuted.TLabel",
        )
        self.installment_detail_meta.pack(side="left", fill="x", expand=True)

        self.detail_tabs = ttk.Notebook(right)
        self.detail_tabs.pack(fill="both", expand=True, pady=(10, 0))
        self.detail_texts: dict[str, tk.Text] = {}
        for label, field in (
            ("Review", "Review"), ("Music", "Music"), ("Arcs", "Arcs"),
            ("Scenes", "Favourite Scenes"), ("History", "History"), ("Ratings", "Ratings"),
        ):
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
                entry["title"], f"{score:.2f}" if score is not None else "—",
                entry["status"], entry["installments"],
            ))
        self._set_status(f"Showing {len(matches):,} matching titles.")

    def _select_library_title(self) -> None:
        selection = self.library_tree.selection()
        if not selection:
            return
        title = selection[0]
        self.current_library_title = title
        rows = self.database.get(title, [])
        self.library_detail_title.config(text=title)
        installments = [str(row.get("Installment", f"Installment {index + 1}"))
                        for index, row in enumerate(rows)]
        self.installment_selector.configure(values=installments)
        if rows:
            self.installment_selector.current(0)
            self._select_installment()

    def _select_installment(self, event=None) -> None:
        if not self.current_library_title:
            return
        index = self.installment_selector.current()
        rows = self.database.get(self.current_library_title, [])
        if index < 0 or index >= len(rows):
            return
        row = rows[index]
        score = core.parse_number(row.get("Score"))
        self.installment_detail_meta.config(
            text=f'{row.get("Episodes", "—")} episodes · '
                 f'{f"{score:.2f}/10" if score is not None else "No score"}'
        )
        for field, widget in self.detail_texts.items():
            widget.configure(state="normal")
            widget.delete("1.0", "end")
            widget.insert("1.0", core.restore_escaped_newlines(row.get(field, "")))
            widget.configure(state="disabled")

    def _make_text(self, parent: tk.Widget, height: int = 10, wrap: str = "word") -> tk.Text:
        text = tk.Text(
            parent, height=height, wrap=wrap, bg="#101a2a", fg=TEXT, insertbackground=TEXT,
            selectbackground=ACCENT_DARK, relief="flat", bd=0, padx=12, pady=10,
            font=("Cascadia Mono", 9), undo=True,
        )
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=text.yview)
        scrollbar.pack(side="right", fill="y")
        text.configure(yscrollcommand=scrollbar.set)
        return text

    def _build_studio(self) -> None:
        # A freshly rebuilt Studio has no loaded editor row yet. Do not write
        # blank widgets back over the previously selected installment.
        self._studio_loaded_row_index = None
        self._page_intro("Review studio", "Write reviews and episode markers together. Drafts autosave as you switch installments.")
        form = ttk.Frame(self.content, style="Panel.TFrame", padding=14)
        form.pack(fill="x", pady=(0, 10))
        fields = ttk.Frame(form, style="Panel.TFrame")
        fields.pack(fill="x")
        self.studio_title = self._studio_field(fields, "Title", 0, "title", "e.g. Vinland Saga", 30)
        self.studio_scores = self._studio_field(fields, "Episode scores", 1, "scores", "9.0, 8.5, 10, ...", 36)
        self.studio_boundaries = self._studio_field(fields, "Boundaries", 2, "boundaries", "0, 12, 24", 18)
        self.studio_types = self._studio_field(fields, "Installment types", 3, "types", "Season, Season", 22)
        self.studio_overrides = self._studio_field(fields, "Final scores (optional)", 4, "overrides", "leave blank to use averages", 26)
        for entry in (self.studio_scores, self.studio_boundaries, self.studio_types, self.studio_overrides):
            entry.bind("<KeyRelease>", self._studio_inputs_changed, add="+")
        controls = ttk.Frame(form, style="Panel.TFrame")
        controls.pack(fill="x", pady=(10, 0))
        ttk.Button(
            controls, text="Create / Update Table",
            style="Accent.TButton", command=self._generate_studio,
        ).pack(side="left")
        ttk.Button(
            controls, text="Save Table…", command=self._export_studio,
        ).pack(side="left", padx=(8, 0))
        ttk.Button(
            controls, text="Add to Database…", command=self._append_studio,
        ).pack(side="left", padx=(8, 0))
        ttk.Button(
            controls, text="Save Draft", command=self._capture_studio_ui,
        ).pack(side="left", padx=(8, 0))
        ttk.Button(
            controls, text="Live Analysis…", command=self._show_live_analysis,
        ).pack(side="left", padx=(8, 0))
        self.studio_meta = ttk.Label(
            self.content, text="Enter episode scores and installment boundaries to preview averages.",
            style="Muted.TLabel",
        )
        self.studio_meta.pack(anchor="w", pady=(0, 7))

        split = ttk.Panedwindow(self.content, orient="vertical")
        split.pack(fill="both", expand=True)
        upper = ttk.Frame(split, style="Panel.TFrame", padding=9)
        lower = ttk.Frame(split, style="Panel.TFrame", padding=8)
        split.add(upper, weight=2)
        split.add(lower, weight=5)
        self.studio_tree = self._tree(
            upper, ("installment", "score", "episodes", "nine", "ten"),
            ("Installment", "Score", "Episodes", "9+ episodes", "10/10"),
            (180, 90, 90, 130, 110),
        )
        self.studio_tree.bind("<<TreeviewSelect>>", lambda event: self._select_studio_row())

        self.studio_tabs = ttk.Notebook(lower)
        self.studio_tabs.pack(fill="both", expand=True)
        self.studio_tabs.bind("<<NotebookTabChanged>>", self._studio_tab_changed)

        review_page = ttk.Frame(self.studio_tabs, style="Panel.TFrame", padding=6)
        tags_page = ttk.Frame(self.studio_tabs, style="Panel.TFrame", padding=6)
        music_page = ttk.Frame(self.studio_tabs, style="Panel.TFrame", padding=6)
        scenes_page = ttk.Frame(self.studio_tabs, style="Panel.TFrame", padding=10)
        history_page = ttk.Frame(self.studio_tabs, style="Panel.TFrame", padding=10)
        for page, label in ((review_page, "Review"), (tags_page, "Episode tags & MVPs"),
                            (music_page, "Music & arcs"), (scenes_page, "Favourite scenes"),
                            (history_page, "Watch history")):
            self.studio_tabs.add(page, text=label)

        self.studio_editors: dict[str, tk.Text] = {}
        self.studio_editors["Review"] = self._make_text(review_page, height=12)
        self.studio_editors["Review"].pack(fill="both", expand=True)
        self.studio_editors["Review"].bind("<KeyRelease>", self._studio_review_changed)
        ttk.Label(
            review_page,
            text="Use headings such as === Season 1 === and ratings such as Main: 8.5 / 10. Similar reviews are searched automatically.",
            style="PanelMuted.TLabel",
        ).pack(anchor="w", pady=(5, 0))

        tag_top = ttk.Frame(tags_page, style="Panel.TFrame")
        tag_top.pack(fill="x", pady=(0, 5))
        ttk.Label(tag_top, text="Show analysis for", style="PanelMuted.TLabel").pack(side="left")
        self.tag_season_filter = ttk.Combobox(tag_top, state="readonly", width=24, values=("All installments",))
        self.tag_season_filter.set("All installments")
        self.tag_season_filter.pack(side="left", padx=(8, 0))
        self.tag_season_filter.bind("<<ComboboxSelected>>", lambda event: self._refresh_studio_analysis(force_tags=True))
        ttk.Label(
            tags_page,
            text="Automatically extracted from the aspsN: and mvpN: lines in each installment's Review tab. Edit the markers in Review; this view is generated for analysis.",
            style="PanelMuted.TLabel", wraplength=900, justify="left",
        ).pack(anchor="w", pady=(0, 5))
        self.studio_tags_editor = self._make_text(tags_page, height=10)
        self.studio_tags_editor.pack(fill="both", expand=True)
        self.studio_tags_editor.insert("1.0", self.studio_tag_text)
        self.studio_tags_editor.configure(state="disabled")

        music_split = ttk.Panedwindow(music_page, orient="horizontal")
        music_split.pack(fill="both", expand=True)
        music_frame = ttk.Frame(music_split, style="Panel.TFrame")
        arcs_frame = ttk.Frame(music_split, style="Panel.TFrame")
        music_split.add(music_frame, weight=1)
        music_split.add(arcs_frame, weight=1)
        music_controls = ttk.Frame(music_frame, style="Panel.TFrame")
        music_controls.pack(fill="x", pady=(0, 5))
        ttk.Label(music_controls, text="Music", style="PanelMuted.TLabel").pack(side="left")
        self.studio_music_worthy = tk.BooleanVar(value=False)
        self.studio_music_toggle = ttk.Checkbutton(
            music_controls, text="Worth checking out",
            variable=self.studio_music_worthy, command=self._toggle_studio_music_worthy,
        )
        self.studio_music_toggle.pack(side="left", padx=(12, 0))
        ttk.Button(
            music_controls, text="Overall music details…",
            command=self._open_music_overall_dialog,
        ).pack(side="right")
        self.studio_editors["Music"] = self._make_text(music_frame, height=12)
        self.studio_editors["Music"].pack(fill="both", expand=True)

        arc_controls = ttk.Frame(arcs_frame, style="Panel.TFrame")
        arc_controls.pack(fill="x", pady=(0, 5))
        ttk.Label(arc_controls, text="Arc ratings / MVPs", style="PanelMuted.TLabel").pack(side="left")
        self.arc_builder_button = ttk.Button(
            arc_controls, text="Build arc ratings…", style="Accent.TButton",
            command=self._open_arc_builder,
        )
        self.arc_builder_button.pack(side="right")
        self.studio_editors["Arcs"] = self._make_text(arcs_frame, height=12)
        self.studio_editors["Arcs"].pack(fill="both", expand=True)
        for field in ("Music", "Arcs"):
            self.studio_editors[field].bind("<KeyRelease>", self._studio_editor_changed)

        ttk.Label(
            scenes_page,
            text="Enter every season in one comma-separated list. Season and episode prefixes stay attached; the combined list is saved in the Average row rather than split into season cells.",
            style="PanelMuted.TLabel", wraplength=900, justify="left",
        ).pack(anchor="w")
        scene_title_row = ttk.Frame(scenes_page, style="Panel.TFrame")
        scene_title_row.pack(fill="x", pady=(5, 8))
        ttk.Label(scene_title_row, text="Title", style="PanelMuted.TLabel").pack(side="left")
        self.studio_scene_title = ttk.Entry(scene_title_row)
        self.studio_scene_title.pack(side="left", fill="x", expand=True, padx=8)
        self.studio_scene_title.insert(0, self.studio_scene_state.get("title", ""))
        ttk.Label(scenes_page, text="Example: s1e1 - 21:22 {S+}, s1e4 - 12:10 {X}, s2e3 - 12:33 {A+}, s2e4 - 10:00 {X}", style="PanelMuted.TLabel").pack(anchor="w")
        self.studio_scene_input = self._make_text(scenes_page, height=6)
        self.studio_scene_input.pack(fill="x", pady=(5, 8))
        self.studio_scene_input.insert("1.0", self.studio_scene_state.get("input", ""))
        self.studio_scene_output = self._make_text(scenes_page, height=6)
        self.studio_scene_output.pack(fill="both", expand=True, pady=(0, 8))
        scene_buttons = ttk.Frame(scenes_page, style="Panel.TFrame")
        scene_buttons.pack(fill="x")
        ttk.Button(scene_buttons, text="Format & apply to table", style="Accent.TButton", command=self._apply_studio_scenes).pack(side="left")
        ttk.Button(scene_buttons, text="Clear scenes", command=self._clear_studio_scenes).pack(side="left", padx=8)
        self.studio_scene_input.bind("<KeyRelease>", self._studio_scene_changed)
        self.studio_scene_title.bind("<KeyRelease>", self._studio_scene_changed)

        history_fields = ttk.Frame(history_page, style="Panel.TFrame")
        history_fields.pack(fill="x")
        self.studio_history_entries: dict[str, ttk.Entry] = {}
        history_labels = (
            ("score", "Current rating", 12),
            ("episodes", "Episodes", 10),
            ("start", "Start date (DD/MM/YYYY)", 18),
            ("end", "End date (DD/MM/YYYY)", 18),
        )
        for column, (key, label, width) in enumerate(history_labels):
            group = ttk.Frame(history_fields, style="Panel.TFrame")
            group.grid(row=0, column=column, sticky="ew", padx=(0, 10))
            ttk.Label(group, text=label, style="PanelMuted.TLabel").pack(anchor="w", pady=(0, 4))
            entry = ttk.Entry(group, width=width)
            entry.pack(fill="x")
            entry.bind("<KeyRelease>", self._studio_history_changed)
            self.studio_history_entries[key] = entry
            history_fields.columnconfigure(column, weight=1)
        ttk.Label(history_page, text="Previous watches — one per line: score, DD/MM/YYYY", style="PanelMuted.TLabel").pack(anchor="w", pady=(10, 4))
        self.studio_history_watches = self._make_text(history_page, height=7)
        self.studio_history_watches.pack(fill="both", expand=True)
        self.studio_history_watches.bind("<KeyRelease>", self._studio_history_changed)
        history_actions = ttk.Frame(history_page, style="Panel.TFrame")
        history_actions.pack(fill="x", pady=(8, 0))
        ttk.Button(history_actions, text="Calculate & apply to selected installment", style="Accent.TButton", command=self._apply_studio_history).pack(side="left")
        ttk.Button(history_actions, text="No history / clear", command=self._clear_studio_history).pack(side="left", padx=8)
        self.studio_history_output = self._make_text(history_page, height=4)
        self.studio_history_output.pack(fill="x", pady=(8, 0))
        self.studio_history_output.configure(state="disabled")

        if self.builder_rows:
            names = [str(row["Installment"]) for row in self.builder_rows if row["Installment"] != "Average"]
            self.tag_season_filter.configure(values=("All installments", *names))
            self.tag_season_filter.set("All installments")
            self._populate_studio_tree()
            selected = str(min(self.builder_selection, len(self.builder_rows) - 1))
            self.studio_tree.selection_set(selected)
            self._select_studio_row()
        else:
            self._refresh_studio_analysis(force_tags=True)

    def _studio_field(self, parent: tk.Widget, label: str, column: int, key: str,
                      hint: str, width: int = 24) -> ttk.Entry:
        entry = self._field(parent, label, column, hint, width)
        saved = self.studio_inputs.get(key)
        if saved is not None:
            entry.delete(0, "end")
            entry.insert(0, saved)
        return entry

    def _field(self, parent: tk.Widget, label: str, column: int, hint: str, width: int = 24) -> ttk.Entry:
        group = ttk.Frame(parent, style="Panel.TFrame")
        group.grid(row=0, column=column, sticky="nsew", padx=(0, 10))
        ttk.Label(group, text=label, style="PanelMuted.TLabel").pack(anchor="w", pady=(0, 5))
        entry = ttk.Entry(group, width=width)
        entry.pack(fill="x")
        entry._review_helper_placeholder = hint
        entry.insert(0, hint)
        entry.bind("<FocusIn>", lambda event, widget=entry, placeholder=hint:
                   widget.delete(0, "end") if widget.get() == placeholder else None)
        parent.columnconfigure(column, weight=1)
        return entry

    @staticmethod
    def _studio_entry_value(entry: ttk.Entry) -> str:
        value = entry.get().strip()
        placeholder = getattr(entry, "_review_helper_placeholder", None)
        return "" if placeholder is not None and value == placeholder else value

    def _studio_calculation(self):
        """Build a side-effect-free preview from the current score inputs."""
        score_text = self._studio_entry_value(self.studio_scores)
        if not score_text:
            return None
        boundary_text = self._studio_entry_value(self.studio_boundaries)
        if not boundary_text:
            raise ValueError("Enter installment boundaries, starting at 0 and ending at the episode count.")
        scores = parse_float_list(score_text)
        boundaries = parse_int_list(boundary_text)
        type_text = self._studio_entry_value(self.studio_types)
        types = [item.strip() for item in type_text.split(",") if item.strip()] if type_text else []
        override_text = self._studio_entry_value(self.studio_overrides)
        overrides = parse_float_list(override_text) if override_text else []
        rows, metadata = core.build_review_rows(scores, boundaries, types, overrides)
        return rows, metadata, boundaries, types

    def _studio_inputs_changed(self, event=None) -> None:
        if self._studio_loading:
            return
        self.studio_inputs = {
            "title": self.studio_title.get(), "scores": self.studio_scores.get(),
            "boundaries": self.studio_boundaries.get(), "types": self.studio_types.get(),
            "overrides": self.studio_overrides.get(),
        }
        self._schedule_studio_analysis()

    def _generate_studio(self) -> None:
        self._studio_inputs_changed()
        self._save_studio_fields(silent=True)
        try:
            calculation = self._studio_calculation()
            if calculation is None:
                raise ValueError("Paste episode scores before calculating the review table.")
            rows, metadata, boundaries, types = calculation
        except ValueError as error:
            messagebox.showerror("Check the input", str(error))
            return
        old_rows = {str(row.get("Installment")): row for row in self.builder_rows}
        for row in rows:
            previous = old_rows.get(str(row.get("Installment")))
            if previous:
                for field in ("Review", "Music", "Arcs", "Favourite Scenes", "History"):
                    if previous.get(field):
                        row[field] = previous[field]
                if "Music Worthy" in previous:
                    row["Music Worthy"] = previous["Music Worthy"]
        self.builder_rows = rows
        self._studio_loaded_row_index = None
        self._update_average_music()
        self.builder_metadata = metadata
        self.builder_boundaries = boundaries
        self.builder_installment_types = types
        self.builder_selection = min(self.builder_selection, len(rows) - 1)
        self._populate_studio_tree()
        self.studio_tree.selection_set(str(self.builder_selection))
        self._select_studio_row()
        names = [str(row["Installment"]) for row in rows if row["Installment"] != "Average"]
        self.tag_season_filter.configure(values=("All installments", *names))
        self.tag_season_filter.set("All installments")
        self._refresh_studio_analysis()
        self._set_status("Calculated. Reviews, tag analysis, scenes, and watch history are part of this draft.")

    def _populate_studio_tree(self) -> None:
        if not hasattr(self, "studio_tree") or not self.studio_tree.winfo_exists():
            return
        for item in self.studio_tree.get_children():
            self.studio_tree.delete(item)
        for index, row in enumerate(self.builder_rows):
            self.studio_tree.insert("", "end", iid=str(index), values=(
                row["Installment"], row["Score"], row["Episodes"], row["9+ Episodes"], row["10/10 Episodes"]))
        if self.builder_rows:
            chosen = str(min(self.builder_selection, len(self.builder_rows) - 1))
            self.studio_tree.selection_set(chosen)

    def _select_studio_row(self) -> None:
        selection = self.studio_tree.selection()
        if not selection or not self.builder_rows:
            return
        selected_index = int(selection[0])
        if selected_index < 0 or selected_index >= len(self.builder_rows):
            return

        # Save only the row whose data is actually loaded into these widgets.
        # On the first selection after rebuilding the Studio, the widgets are
        # new and blank; writing them to the previous index deleted that row.
        if self._studio_loaded_row_index is not None:
            self._save_studio_fields(silent=True)
            if self._history_state_loaded:
                self._save_studio_history_state()

        self.builder_selection = selected_index
        row = self.builder_rows[selected_index]
        self._studio_loading = True
        try:
            self.studio_editors["Music"].configure(state="normal")
            for field, editor in self.studio_editors.items():
                editor.delete("1.0", "end")
                editor.insert("1.0", str(row.get(field, "")))
        finally:
            self._studio_loading = False
        self._studio_loaded_row_index = selected_index

        is_average = str(row.get("Installment", "")) == "Average"
        music_value = str(row.get("Music", "")).strip()
        inferred_worthy = bool(music_value and music_value.casefold() not in {
            "unworthy", "unworthy.", "no information available.",
        })
        is_worthy = bool(row.get("Music Worthy", inferred_worthy))
        self.studio_music_worthy.set(is_worthy and not is_average)
        if is_average:
            self.studio_music_toggle.state(["disabled"])
            self.studio_editors["Music"].configure(state="disabled")
        else:
            self.studio_music_toggle.state(["!disabled"])
        self.arc_builder_button.configure(
            text="Build overall arc summary…" if is_average else "Build arc ratings…"
        )
        self._load_studio_history_state()
        if is_average and self.live_analysis_notebook is not None and self.live_analysis_aspects_page is not None:
            self.live_analysis_notebook.select(self.live_analysis_aspects_page)
        if not self.studio_scene_title.get().strip():
            self.studio_scene_title.insert(0, self.studio_title.get().strip())
        self._sync_episode_tags_from_reviews()
        self._refresh_studio_analysis()

    def _save_studio_fields(self, silent: bool = False) -> None:
        loaded_index = self._studio_loaded_row_index
        if loaded_index is None or not self.builder_rows or not 0 <= loaded_index < len(self.builder_rows):
            return
        row = self.builder_rows[loaded_index]
        is_average = str(row.get("Installment", "")) == "Average"
        for field, editor in self.studio_editors.items():
            value = editor.get("1.0", "end-1c").strip()
            if field == "Music" and not is_average and hasattr(self, "studio_music_worthy"):
                is_worthy = self.studio_music_worthy.get()
                row["Music Worthy"] = is_worthy
                value = value if is_worthy else "Unworthy."
            row[field] = value
        if not is_average:
            self._update_average_music()
        if not silent:
            self._set_status(f"Saved fields for {row['Installment']}.")

    def _sync_episode_tags_from_reviews(self) -> None:
        if not self.builder_rows:
            self.studio_tag_text = ""
        else:
            reviews = [
                str(row.get("Review", ""))
                for row in self.builder_rows
                if str(row.get("Installment", "")).casefold() != "average"
            ]
            self.studio_tag_text = core.extract_episode_tags_from_reviews(reviews)
        editor = getattr(self, "studio_tags_editor", None)
        if editor is not None and editor.winfo_exists():
            editor.configure(state="normal")
            editor.delete("1.0", "end")
            editor.insert("1.0", self.studio_tag_text)
            editor.configure(state="disabled")

    def _capture_studio_ui(self) -> None:
        if not hasattr(self, "studio_title") or not self.studio_title.winfo_exists():
            return
        self._studio_inputs_changed()
        self._save_studio_fields(silent=True)
        self._sync_episode_tags_from_reviews()
        if hasattr(self, "studio_scene_title") and self.studio_scene_title.winfo_exists():
            self.studio_scene_state = {"title": self.studio_scene_title.get(),
                                       "input": self.studio_scene_input.get("1.0", "end-1c")}
        if hasattr(self, "studio_history_entries") and self.studio_history_entries:
            self._save_studio_history_state()
        self._set_status("Review draft saved in the current session.")

    def _update_average_music(self) -> None:
        if not self.builder_rows:
            return
        average = next(
            (row for row in self.builder_rows if str(row.get("Installment", "")).casefold() == "average"),
            None,
        )
        if average is None:
            return
        try:
            total = int(self.builder_music_total_tracks) if self.builder_music_total_tracks.strip() else None
        except ValueError:
            total = None
        if total is not None and total <= 0:
            total = None
        installments = [
            row for row in self.builder_rows
            if str(row.get("Installment", "")).casefold() != "average"
        ]
        average["Music"] = core.music_average(
            installments, total, self.builder_music_composers,
        )
        if (
            self.builder_rows[self.builder_selection] is average
            and hasattr(self, "studio_editors")
            and "Music" in self.studio_editors
        ):
            editor = self.studio_editors["Music"]
            editor.configure(state="normal")
            editor.delete("1.0", "end")
            editor.insert("1.0", str(average["Music"]))
            editor.configure(state="disabled")

    def _toggle_studio_music_worthy(self) -> None:
        if not self.builder_rows or self.builder_selection >= len(self.builder_rows):
            return
        row = self.builder_rows[self.builder_selection]
        if str(row.get("Installment", "")) == "Average":
            self.studio_music_worthy.set(False)
            return
        editor = self.studio_editors["Music"]
        if self.studio_music_worthy.get():
            if editor.get("1.0", "end-1c").strip().casefold() in {"unworthy", "unworthy."}:
                editor.delete("1.0", "end")
        else:
            editor.delete("1.0", "end")
            row["Music"] = "Unworthy."
        self._save_studio_fields(silent=True)
        self._set_status(
            f'Music marked {"worthy" if self.studio_music_worthy.get() else "unworthy"} '
            f'for {row["Installment"]}.'
        )

    def _open_music_overall_dialog(self) -> None:
        if not self.builder_rows:
            messagebox.showinfo("No review draft", "Calculate the review table first.")
            return
        window = tk.Toplevel(self)
        window.title("Overall music summary")
        window.geometry("680x330")
        window.minsize(560, 280)
        window.transient(self)
        window.grab_set()
        panel = ttk.Frame(window, style="Panel.TFrame", padding=18)
        panel.pack(fill="both", expand=True)
        ttk.Label(
            panel, text="Overall OST / OP / ED summary",
            style="Title.TLabel",
        ).pack(anchor="w", pady=(0, 6))
        ttk.Label(
            panel,
            text="Qualifying lines in installment Music fields are counted automatically. Enter the total number of openings, OSTs and endings, then add composer credits.",
            style="PanelMuted.TLabel", wraplength=620, justify="left",
        ).pack(anchor="w", pady=(0, 14))
        ttk.Label(panel, text="Total music tracks across the series", style="PanelMuted.TLabel").pack(anchor="w")
        total_entry = ttk.Entry(panel)
        total_entry.pack(fill="x", pady=(4, 12))
        total_entry.insert(0, self.builder_music_total_tracks)
        ttk.Label(panel, text="Composers (include the installment / OST / OP / ED)", style="PanelMuted.TLabel").pack(anchor="w")
        composer_entry = ttk.Entry(panel)
        composer_entry.pack(fill="x", pady=(4, 16))
        composer_entry.insert(0, self.builder_music_composers)
        actions = ttk.Frame(panel, style="Panel.TFrame")
        actions.pack(fill="x")
        ttk.Button(
            actions, text="Open OST file renamer…",
            command=self._open_studio_music_renamer,
        ).pack(side="left")
        def apply() -> None:
            total_text = total_entry.get().strip()
            try:
                total = int(total_text) if total_text else None
                if total is not None and total <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Invalid track count", "Enter a positive whole number of total tracks.", parent=window)
                return
            self.builder_music_total_tracks = total_text
            self.builder_music_composers = composer_entry.get().strip()
            self._update_average_music()
            window.destroy()
            self._set_status("Overall music percentage and composer credits updated.")
        ttk.Button(actions, text="Cancel", command=window.destroy).pack(side="right")
        ttk.Button(
            actions, text="Apply overall music details",
            style="Accent.TButton", command=apply,
        ).pack(side="right", padx=(0, 8))

    def _open_studio_music_renamer(self) -> None:
        window = tk.Toplevel(self)
        window.title("Review Studio — OST file renamer")
        window.geometry("1100x720")
        window.minsize(900, 560)
        window.transient(self)
        panel = ttk.Frame(window, style="Panel.TFrame", padding=14)
        panel.pack(fill="both", expand=True)
        ttk.Label(
            panel, text="OST file renamer",
            style="Title.TLabel",
        ).pack(anchor="w", pady=(0, 8))
        ttk.Label(
            panel,
            text="Paste the OST entries from your Music fields, preview the filename changes, then apply only conflict-free renames.",
            style="PanelMuted.TLabel", wraplength=1000, justify="left",
        ).pack(anchor="w", pady=(0, 12))
        self._build_music_renamer(panel)

    def _studio_editor_changed(self, event=None) -> None:
        self._save_studio_fields(silent=True)
        self._schedule_studio_analysis()

    def _studio_review_changed(self, event=None) -> None:
        self._save_studio_fields(silent=True)
        self._sync_episode_tags_from_reviews()
        self._schedule_studio_analysis()

    def _studio_tags_changed(self, event=None) -> None:
        # Episode tags are derived from the Review fields; this hook remains
        # for compatibility with any future editable advanced-mode control.
        if self._studio_loading:
            return
        self.studio_tag_text = self.studio_tags_editor.get("1.0", "end-1c")
        self._schedule_studio_analysis()

    def _studio_scene_changed(self, event=None) -> None:
        self.studio_scene_state = {"title": self.studio_scene_title.get(),
                                   "input": self.studio_scene_input.get("1.0", "end-1c")}

    def _studio_history_changed(self, event=None) -> None:
        self._save_studio_history_state()

    def _schedule_studio_analysis(self) -> None:
        if self._analysis_after_id is not None:
            try:
                self.after_cancel(self._analysis_after_id)
            except tk.TclError:
                pass
        self._analysis_after_id = self.after(220, self._refresh_studio_analysis)

    def _studio_tab_changed(self, event=None) -> None:
        self._refresh_studio_analysis()

    def _show_live_analysis(self) -> None:
        if self.live_analysis_window is not None and self.live_analysis_window.winfo_exists():
            self.live_analysis_window.deiconify()
            self.live_analysis_window.lift()
            self._refresh_studio_analysis()
            return
        window = tk.Toplevel(self)
        self.live_analysis_window = window
        window.title("Review Helper — Live Analysis")
        window.geometry("1120x700")
        window.minsize(900, 520)
        window.transient(self)
        window.configure(bg=BG)
        ttk.Label(
            window, text="LIVE ANALYSIS",
            style="Title.TLabel",
        ).pack(anchor="w", padx=18, pady=(16, 4))
        self.live_analysis_var = tk.StringVar(value="Review comparisons and preliminary ASPS tables appear here.")
        ttk.Label(
            window, textvariable=self.live_analysis_var, style="Muted.TLabel",
            wraplength=1040, justify="left",
        ).pack(anchor="w", padx=18, pady=(0, 12))

        notebook = ttk.Notebook(window)
        notebook.pack(fill="both", expand=True, padx=18, pady=(0, 18))
        matches_page = ttk.Frame(notebook, style="Panel.TFrame", padding=10)
        aspects_page = ttk.Frame(notebook, style="Panel.TFrame", padding=10)
        notebook.add(matches_page, text="Review comparisons")
        notebook.add(aspects_page, text="Preliminary Aspects Table")
        self.live_analysis_notebook = notebook
        self.live_analysis_aspects_page = aspects_page
        if (
            self.builder_rows
            and str(self.builder_rows[min(self.builder_selection, len(self.builder_rows) - 1)].get("Installment", "")).casefold() == "average"
        ):
            notebook.select(aspects_page)

        match_controls = ttk.Frame(matches_page, style="Panel.TFrame")
        match_controls.pack(fill="x", pady=(0, 8))
        ttk.Label(
            match_controls,
            text="Match rule: same installment section + category, within score tolerance (±)",
            style="PanelMuted.TLabel",
        ).pack(side="left")
        self.live_analysis_tolerance = ttk.Spinbox(
            match_controls, from_=0, to=10, increment=0.5, width=6,
        )
        self.live_analysis_tolerance.set("1.0")
        self.live_analysis_tolerance.pack(side="left", padx=(8, 0))
        self.live_analysis_tolerance.bind("<KeyRelease>", lambda event: self._schedule_studio_analysis())
        self.live_analysis_tolerance.bind("<FocusOut>", lambda event: self._refresh_studio_analysis())
        self.live_analysis_tree = self._tree(
            matches_page, ("item", "detail", "result"),
            ("Title / installment", "Category / range", "Comparison / totals"),
            (280, 260, 500),
        )
        self.live_analysis_tree.bind("<Double-1>", self._open_live_match)

        ttk.Label(
            aspects_page,
            text="Episode-by-episode positive / negative aspect marks, grouped by the current installment boundaries.",
            style="PanelMuted.TLabel",
        ).pack(anchor="w", pady=(0, 8))
        aspect_columns = ("episode", *core.SHORT_CATEGORIES)
        aspect_headings = ("Episode", *core.SHORT_CATEGORIES)
        aspect_widths = (230, *(76 for _ in core.SHORT_CATEGORIES))
        self.live_analysis_aspects = self._tree(
            aspects_page, aspect_columns, aspect_headings, aspect_widths,
        )
        self.live_analysis_aspects.tag_configure(
            "section", background=PANEL_ALT, foreground=ACCENT,
            font=("Segoe UI Semibold", 9),
        )
        self.live_analysis_aspects.tag_configure(
            "total", background="#263852", foreground=TEXT,
            font=("Segoe UI Semibold", 9),
        )

        window.protocol("WM_DELETE_WINDOW", self._close_live_analysis)
        self._refresh_studio_analysis()

    def _close_live_analysis(self) -> None:
        if self.live_analysis_window is not None:
            try:
                self.live_analysis_window.destroy()
            except tk.TclError:
                pass
        self.live_analysis_window = None
        self.live_analysis_tree = None
        self.live_analysis_aspects = None
        self.live_analysis_notebook = None
        self.live_analysis_aspects_page = None

    def _refresh_studio_analysis(self, force_tags: bool = False) -> None:
        self._analysis_after_id = None
        has_live_window = (
            getattr(self, "live_analysis_tree", None) is not None
            and self.live_analysis_tree.winfo_exists()
        )
        if has_live_window:
            for item in self.live_analysis_tree.get_children():
                self.live_analysis_tree.delete(item)

        calculation = None
        calculation_error = None
        try:
            calculation = self._studio_calculation()
        except ValueError as error:
            calculation_error = str(error)

        preview_rows = preview_metadata = preview_boundaries = None
        if calculation is not None:
            preview_rows, preview_metadata, preview_boundaries, _ = calculation
            self.studio_meta.config(
                text=(
                    f'Live preview · {preview_metadata["episode_count"]} episodes · '
                    f'episode average {preview_metadata["weighted_average"]}/10 · '
                    f'weighted installment score {preview_metadata["user_average"]}/10 · '
                    f'9+ {preview_metadata["nine_plus"]} · perfect 10s {preview_metadata["ten"]}'
                )
            )
        elif calculation_error:
            self.studio_meta.config(text=f"Score preview unavailable: {calculation_error}")
        else:
            self.studio_meta.config(text="Enter episode scores and installment boundaries to preview averages.")

        if self.builder_rows:
            self._save_studio_fields(silent=True)
            selected = self.builder_rows[min(self.builder_selection, len(self.builder_rows) - 1)]
        else:
            selected = None

        tag_text = self.studio_tags_editor.get("1.0", "end-1c") if hasattr(self, "studio_tags_editor") else self.studio_tag_text
        aspect_rows = preview_rows if preview_rows is not None else self.builder_rows
        aspect_boundaries = preview_boundaries if preview_rows is not None else self.builder_boundaries
        aspect_names = [
            str(row["Installment"]) for row in aspect_rows
            if row.get("Installment") != "Average"
        ] if aspect_rows else []
        if (
            hasattr(self, "live_analysis_aspects")
            and self.live_analysis_aspects is not None
            and self.live_analysis_aspects.winfo_exists()
        ):
            for item in self.live_analysis_aspects.get_children():
                self.live_analysis_aspects.delete(item)
            aspect_rows = core.build_aspects_table_rows(
                tag_text, aspect_boundaries or [], aspect_names,
            )
            for kind, values in aspect_rows:
                self.live_analysis_aspects.insert(
                    "", "end", values=values, tags=(kind,),
                )
            if not aspect_rows:
                self.live_analysis_var.set(
                    "Build the review table to create installment boundaries, then episode aspect marks will appear in this grid."
                )

        if not has_live_window:
            return

        tab = self.studio_tabs.tab(self.studio_tabs.select(), "text") if self.studio_tabs.select() else "Review"
        show_tags = force_tags or tab == "Episode tags & MVPs"

        if not show_tags and tab == "Review" and selected is not None:
            # Compare whichever installment is currently being edited. Average
            # reviews can contain several season sections; individual season
            # reviews can be compared too when they contain a section heading.
            review = str(selected.get("Review", ""))
            parsed = core.parse_review_categories(review)
            if not parsed:
                self.live_analysis_var.set("Waiting for category scores. Use === Season 1 === and Main: 8.5 / 10.")
                return
            try:
                tolerance = max(0.0, float(self.live_analysis_tolerance.get()))
            except (ValueError, tk.TclError):
                tolerance = 1.0
            matches = core.find_similar_review_matches(
                self.database, review, tolerance=tolerance,
            )
            titles = {str(item["title"]) for item in matches}
            self.live_analysis_var.set(
                f'{sum(len(values) for values in parsed.values())} category scores detected. '
                f'{len(matches)} matching category scores across {len(titles)} archived titles '
                f'(±{tolerance:g}). Matching requires the same section and category; widen the tolerance to see less similar scores.'
            )
            for index, match in enumerate(matches):
                self.live_analysis_tree.insert("", "end", iid=f"match-{index}", values=(
                    match["title"], f'{match["section"]} · {match["category"]}',
                    f'{match["old"]:.2f} → {match["new"]:.2f} ({match["delta"]:+.2f})'))
            return

        if not show_tags and tab == "Review" and selected is None:
            if preview_rows is None:
                self.live_analysis_var.set(
                    calculation_error or "Enter episode scores and boundaries. Their installment averages will appear here."
                )
                return
            self.live_analysis_var.set(
                f'{preview_metadata["episode_count"]} episode scores · '
                f'overall episode average {preview_metadata["weighted_average"]}/10 · '
                f'weighted final score {preview_metadata["user_average"]}/10. '
                "Press Calculate & build review table to create editable installment rows."
            )
            for index, row in enumerate(preview_rows):
                self.live_analysis_tree.insert("", "end", iid=f"score-{index}", values=(
                    row["Installment"], f'{row["Episodes"]} episodes',
                    f'{row["Score"]} · raw average {row["Ratings"]}'
                ))
            return

        # Use current valid boundaries for live ASPS analysis. If inputs are
        # temporarily invalid while editing, retain the last built segments.
        if preview_rows is not None:
            segment_rows = preview_rows
            segment_boundaries = preview_boundaries
        elif self.builder_rows:
            segment_rows = self.builder_rows
            segment_boundaries = self.builder_boundaries
        else:
            self.live_analysis_var.set(
                calculation_error or "Enter episode scores and boundaries before analysing ASPS markers."
            )
            return

        names = [str(row["Installment"]) for row in segment_rows if row["Installment"] != "Average"]
        if not segment_boundaries or len(segment_boundaries) != len(names) + 1:
            self.live_analysis_var.set("The score boundaries do not match the installment rows. Check the boundary input.")
            return

        summaries = core.summarize_episode_tags_by_segments(tag_text, segment_boundaries, names)
        chosen = self.tag_season_filter.get() if hasattr(self, "tag_season_filter") else "All installments"
        if chosen and chosen != "All installments":
            summaries = [summary for summary in summaries if summary["installment"] == chosen]
        if not any(summary["tagged_episodes"] or summary["mvps"] for summary in summaries):
            self.live_analysis_var.set(
                "Paste mvpN / aspsN lines in Episode tags & MVPs. Results are grouped using the current installment boundaries."
            )
        else:
            self.live_analysis_var.set(
                "Per-installment totals. Category marks and MVP counts are separated by season, part, movie, or OVA."
            )
        for index, summary in enumerate(summaries):
            category_bits = []
            for category, counts in summary["categories"].items():
                if counts[0] or counts[1]:
                    category_bits.append(f'{category} +{counts[0]}/-{counts[1]}')
            mvp_bits = [f"{name} ×{count}" for name, count in summary["mvps"].most_common(4)]
            first_episode, last_episode = summary["range"]
            result = " · ".join(category_bits[:4]) or "No category marks"
            if mvp_bits:
                result += " | MVP: " + ", ".join(mvp_bits)
            self.live_analysis_tree.insert("", "end", iid=f"segment-{index}", values=(
                summary["installment"],
                f'Episodes {first_episode}–{last_episode} · tagged {summary["tagged_episodes"]}',
                result,
            ))

    def _open_live_match(self, event=None) -> None:
        selection = self.live_analysis_tree.selection()
        if not selection:
            return
        values = self.live_analysis_tree.item(selection[0], "values")
        if not values or str(values[0]).startswith(("Season ", "Movie ", "OVA ")):
            return
        title = str(values[0])
        if title in self.database:
            self.show_view("Library")
            self.library_filter.delete(0, "end")
            self.library_filter.insert(0, title)
            self._filter_library()
            children = self.library_tree.get_children()
            if children:
                self.library_tree.selection_set(children[0])
                self._select_library_title()

    def _open_arc_builder(self) -> None:
        if not self.builder_rows or self.builder_selection >= len(self.builder_rows):
            messagebox.showinfo("No review draft", "Calculate the review table before building arc ratings.")
            return
        row = self.builder_rows[self.builder_selection]
        installment = str(row.get("Installment", ""))
        if installment.casefold() == "average":
            self._open_overall_arc_summary()
            return
        try:
            scores = parse_float_list(self._studio_entry_value(self.studio_scores))
        except ValueError as error:
            messagebox.showerror("Episode scores unavailable", str(error))
            return
        if self.builder_selection >= len(self.builder_boundaries) - 1:
            messagebox.showerror("Installment boundaries unavailable", "Rebuild the review table before rating arcs.")
            return
        segment_start = self.builder_boundaries[self.builder_selection]
        segment_end = self.builder_boundaries[self.builder_selection + 1]
        episode_count = segment_end - segment_start
        if episode_count <= 0 or segment_end > len(scores):
            messagebox.showerror("Invalid installment range", "The selected installment does not match the current episode scores.")
            return

        window = tk.Toplevel(self)
        window.title(f"Build arc ratings — {installment}")
        window.geometry("900x700")
        window.minsize(760, 560)
        window.transient(self)
        window.grab_set()
        panel = ttk.Frame(window, style="Panel.TFrame", padding=16)
        panel.pack(fill="both", expand=True)
        ttk.Label(
            panel, text=f"Arc ratings · {installment}",
            style="Title.TLabel",
        ).pack(anchor="w", pady=(0, 5))
        ttk.Label(
            panel,
            text=f"Define cumulative episode boundaries for this installment (0 to {episode_count}). "
                 "The app calculates each arc's preliminary average first; you can then enter the official score and MVP.",
            style="PanelMuted.TLabel", wraplength=820, justify="left",
        ).pack(anchor="w", pady=(0, 12))

        fields = ttk.Frame(panel, style="Panel.TFrame")
        fields.pack(fill="x")
        ttk.Label(fields, text="Arc boundaries", style="PanelMuted.TLabel").grid(row=0, column=0, sticky="w")
        saved_arcs = self.builder_arcs.get(installment, [])
        saved_boundaries: list[int] = []
        if saved_arcs:
            candidate = [
                int(saved_arcs[0]["start"]) - segment_start - 1,
                *(int(arc["end"]) - segment_start for arc in saved_arcs),
            ]
            if (
                candidate[0] == 0 and candidate[-1] == episode_count
                and len(candidate) == len(saved_arcs) + 1
                and all(left < right for left, right in zip(candidate, candidate[1:]))
            ):
                saved_boundaries = candidate
        boundaries_entry = ttk.Entry(fields)
        boundaries_entry.insert(
            0, ", ".join(map(str, saved_boundaries)) if saved_boundaries else f"0, {episode_count}"
        )
        boundaries_entry.grid(row=1, column=0, sticky="ew", padx=(0, 10))
        ttk.Label(fields, text="Arc names (comma-separated)", style="PanelMuted.TLabel").grid(row=0, column=1, sticky="w")
        names_entry = ttk.Entry(fields)
        names_entry.insert(
            0, ", ".join(str(arc["name"]) for arc in saved_arcs) if saved_boundaries else "Arc 1"
        )
        names_entry.grid(row=1, column=1, sticky="ew")
        fields.columnconfigure(0, weight=1)
        fields.columnconfigure(1, weight=2)

        ttk.Label(
            panel, text="Official ratings (comma-separated; prefilled with episode averages)",
            style="PanelMuted.TLabel",
        ).pack(anchor="w", pady=(12, 4))
        ratings_entry = ttk.Entry(panel)
        ratings_entry.pack(fill="x")
        if saved_boundaries:
            rating_defaults = ", ".join(f'{float(arc["rating"]):.2f}' for arc in saved_arcs)
        else:
            rating_defaults = f"{sum(scores[segment_start:segment_end]) / episode_count:.2f}"
        ratings_entry.insert(0, rating_defaults)

        ttk.Label(
            panel, text="Official arc MVPs (comma-separated, in arc order)",
            style="PanelMuted.TLabel",
        ).pack(anchor="w", pady=(12, 4))
        mvps_entry = ttk.Entry(panel)
        mvps_entry.pack(fill="x")
        if saved_boundaries:
            mvps_entry.insert(0, ", ".join(str(arc.get("mvp", "")) for arc in saved_arcs))

        ttk.Label(
            panel, text="Arc notes / review (separate multiple arcs with a line containing ---)",
            style="PanelMuted.TLabel",
        ).pack(anchor="w", pady=(12, 4))
        notes_editor = self._make_text(panel, height=10)
        notes_editor.pack(fill="both", expand=True, pady=(0, 8))
        if saved_boundaries:
            notes_editor.insert("1.0", "\n---\n".join(str(arc.get("notes", "")) for arc in saved_arcs))

        preview_var = tk.StringVar(value="Preliminary average will be shown here.")
        ttk.Label(
            panel, textvariable=preview_var, style="PanelMuted.TLabel",
            wraplength=820, justify="left",
        ).pack(anchor="w", pady=(0, 10))

        def calculate_arcs(show_errors: bool = True):
            try:
                boundaries = parse_int_list(boundaries_entry.get())
                if len(boundaries) < 2 or boundaries[0] != 0 or boundaries[-1] != episode_count:
                    raise ValueError(f"Boundaries must start at 0 and end at {episode_count}.")
                if any(left >= right for left, right in zip(boundaries, boundaries[1:])):
                    raise ValueError("Arc boundaries must be strictly increasing.")
                names = [name.strip() for name in names_entry.get().split(",") if name.strip()]
                arc_count = len(boundaries) - 1
                if len(names) != arc_count:
                    raise ValueError(f"Enter exactly {arc_count} arc names.")
                averages = []
                for start, end in zip(boundaries, boundaries[1:]):
                    values = scores[segment_start + start:segment_start + end]
                    if not values:
                        raise ValueError("Each arc must contain at least one episode.")
                    averages.append(round(sum(values) / len(values), 2))
                return boundaries, names, averages
            except ValueError as error:
                if show_errors:
                    messagebox.showerror("Check the arc input", str(error), parent=window)
                return None

        def preview() -> None:
            data = calculate_arcs()
            if data is None:
                return
            boundaries, names, averages = data
            lines = []
            tag_text = self.studio_tags_editor.get("1.0", "end-1c")
            for index, (name, start, end, average) in enumerate(
                zip(names, boundaries, boundaries[1:], averages)
            ):
                first_episode = segment_start + start + 1
                last_episode = segment_start + end
                mvp_counts = core.arc_mvp_summary(tag_text, first_episode, last_episode)
                mvp_text = ", ".join(f"{person} ×{count}" for person, count in mvp_counts) or "No episode MVPs"
                lines.append(
                    f"{name}: {average:.2f}/10 preliminary · episodes {first_episode}–{last_episode} · {mvp_text}"
                )
            preview_var.set("\n".join(lines))
            ratings_entry.delete(0, "end")
            ratings_entry.insert(0, ", ".join(f"{value:.2f}" for value in averages))

        def apply() -> None:
            data = calculate_arcs()
            if data is None:
                return
            boundaries, names, averages = data
            rating_text = ratings_entry.get().strip()
            try:
                ratings = parse_float_list(rating_text) if rating_text else list(averages)
                if len(ratings) != len(averages):
                    raise ValueError(f"Enter exactly {len(averages)} official ratings, or use the prefilled preliminary averages.")
            except ValueError as error:
                messagebox.showerror("Invalid arc ratings", str(error), parent=window)
                return
            mvp_names = [value.strip() for value in mvps_entry.get().split(",")]
            mvp_names.extend([""] * (len(names) - len(mvp_names)))
            note_blocks = re.split(r"^\s*---\s*$", notes_editor.get("1.0", "end-1c"), flags=re.M)
            note_blocks.extend([""] * (len(names) - len(note_blocks)))
            tag_text = self.studio_tags_editor.get("1.0", "end-1c")
            built = []
            for index, (name, start, end, rating, average) in enumerate(
                zip(names, boundaries, boundaries[1:], ratings, averages)
            ):
                first_episode = segment_start + start + 1
                last_episode = segment_start + end
                notes = note_blocks[index].strip()
                section = core.format_arc_section(
                    name, first_episode, last_episode, rating, average,
                    mvp_names[index], tag_text, notes,
                )
                built.append({
                    "name": name, "start": first_episode, "end": last_episode,
                    "rating": rating, "average": average, "mvp": mvp_names[index],
                    "notes": notes, "text": section,
                })
            self.builder_arcs[installment] = built
            row["Arcs"] = "\n\n".join(arc["text"] for arc in built)
            if self.builder_selection == self.builder_rows.index(row):
                editor = self.studio_editors["Arcs"]
                editor.delete("1.0", "end")
                editor.insert("1.0", str(row["Arcs"]))
            self._populate_studio_tree()
            self._set_status(f"Added {len(built)} guided arc rating(s) to {installment}.")
            window.destroy()

        action_row = ttk.Frame(panel, style="Panel.TFrame")
        action_row.pack(fill="x")
        ttk.Button(action_row, text="Preview averages", command=preview).pack(side="left")
        ttk.Button(action_row, text="Cancel", command=window.destroy).pack(side="right")
        ttk.Button(
            action_row, text="Apply arc ratings", style="Accent.TButton", command=apply,
        ).pack(side="right", padx=(0, 8))
        preview()

    def _open_overall_arc_summary(self) -> None:
        arcs = [
            arc
            for row in self.builder_rows
            if str(row.get("Installment", "")).casefold() != "average"
            for arc in self.builder_arcs.get(str(row.get("Installment", "")), [])
        ]
        if not arcs:
            messagebox.showinfo(
                "No arc ratings yet",
                "Build the arc ratings for each installment first. The Average row will then combine and rank them.",
            )
            return
        window = tk.Toplevel(self)
        window.title("Overall arc ranking and MVPs")
        window.geometry("760x560")
        window.minsize(640, 440)
        window.transient(self)
        window.grab_set()
        panel = ttk.Frame(window, style="Panel.TFrame", padding=16)
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, text="Overall arcs and MVPs", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            panel,
            text="Rank every arc using its number, then enter the overall show MVP. Episode MVP totals and official arc-MVP totals are calculated automatically.",
            style="PanelMuted.TLabel", wraplength=700, justify="left",
        ).pack(anchor="w", pady=(4, 12))
        arc_lines = []
        for index, arc in enumerate(arcs, 1):
            arc_lines.append(
                f'{index}. {arc["name"]} [{arc["start"]}–{arc["end"]}] · '
                f'{float(arc["rating"]):.2f}/10 (episode avg {float(arc["average"]):.2f})'
            )
        ttk.Label(
            panel, text="\n".join(arc_lines), style="Panel.TLabel",
            wraplength=700, justify="left",
        ).pack(anchor="w", pady=(0, 14))
        ttk.Label(panel, text="Official MVP of the show", style="PanelMuted.TLabel").pack(anchor="w")
        show_mvp_entry = ttk.Entry(panel)
        show_mvp_entry.pack(fill="x", pady=(4, 12))
        ttk.Label(
            panel, text=f"Arc ranking (enter all numbers 1–{len(arcs)}, best first)",
            style="PanelMuted.TLabel",
        ).pack(anchor="w")
        ranking_entry = ttk.Entry(panel)
        ranking_entry.pack(fill="x", pady=(4, 14))
        ranking_entry.insert(0, ", ".join(str(index) for index in range(1, len(arcs) + 1)))

        def apply() -> None:
            try:
                ranking = parse_int_list(ranking_entry.get())
                if len(ranking) != len(arcs) or sorted(ranking) != list(range(1, len(arcs) + 1)):
                    raise ValueError(f"Rank each arc exactly once using numbers 1 to {len(arcs)}.")
            except ValueError as error:
                messagebox.showerror("Invalid arc ranking", str(error), parent=window)
                return
            ranked = [arcs[index - 1] for index in ranking]
            _, episode_mvps = core.parse_episode_tags(
                self.studio_tags_editor.get("1.0", "end-1c")
            )
            official_counts: dict[str, int] = {}
            for arc in arcs:
                name = str(arc.get("mvp", "")).strip()
                if name:
                    official_counts[name] = official_counts.get(name, 0) + 1
            official_text = ", ".join(
                f"{name} [x{count}]" for name, count in
                sorted(official_counts.items(), key=lambda item: (-item[1], item[0].casefold()))
            ) or "None."
            episode_text = "\n".join(
                f" : {index} : {name}: {count}."
                for index, (name, count) in enumerate(episode_mvps.most_common(), 1)
            ) or "No episode MVP entries."
            lines = [
                "** Arcs **",
                *(
                    f'{index}. {arc["name"]} [{arc["start"]} - {arc["end"]}] '
                    f'({float(arc["rating"]):.2f}/10 · AVG: {float(arc["average"]):.2f})'
                    for index, arc in enumerate(ranked, 1)
                ),
                "",
                "** MVPs: **",
                f'- Official MVP: {show_mvp_entry.get().strip() or "Not specified"}',
                f"- Official MVPs by count: {official_text}",
                "- MVPs by count:",
                episode_text,
            ]
            output = "\n".join(lines)
            average_row = next(
                (row for row in self.builder_rows if str(row.get("Installment", "")).casefold() == "average"),
                None,
            )
            if average_row is not None:
                average_row["Arcs"] = output
                if self.builder_selection == self.builder_rows.index(average_row):
                    editor = self.studio_editors["Arcs"]
                    editor.delete("1.0", "end")
                    editor.insert("1.0", output)
            self._populate_studio_tree()
            self._set_status("Overall arc ranking and MVP summary applied to the Average row.")
            window.destroy()

        actions = ttk.Frame(panel, style="Panel.TFrame")
        actions.pack(fill="x", side="bottom")
        ttk.Button(actions, text="Cancel", command=window.destroy).pack(side="right")
        ttk.Button(
            actions, text="Apply overall arc summary",
            style="Accent.TButton", command=apply,
        ).pack(side="right", padx=(0, 8))

    def _apply_studio_scenes(self) -> None:
        if not self.builder_rows:
            messagebox.showinfo("No review draft", "Calculate the review table first.")
            return
        try:
            scene_text = self.studio_scene_input.get("1.0", "end-1c")
            # Validate each season-coded entry and keep the entire list intact.
            core.format_favourite_scenes(
                self.studio_scene_title.get().strip() or self.studio_title.get().strip(),
                scene_text,
            )
            unified = core.format_favourite_scenes_unified(scene_text)
        except ValueError as error:
            messagebox.showerror("Could not format scenes", str(error))
            return
        for row in self.builder_rows:
            row["Favourite Scenes"] = (
                unified if str(row.get("Installment", "")).casefold() == "average" else ""
            )
        self.studio_scene_output.delete("1.0", "end")
        self.studio_scene_output.insert("1.0", unified or "No scenes entered.")
        self.studio_scene_state = {
            "title": self.studio_scene_title.get(),
            "input": scene_text,
        }
        self._populate_studio_tree()
        self._set_status("The complete season-aware Favourite Scenes list was saved to the Average row.")

    def _clear_studio_scenes(self) -> None:
        if not self.builder_rows:
            return
        self.studio_scene_input.delete("1.0", "end")
        self.studio_scene_output.delete("1.0", "end")
        self.studio_scene_state = {"title": self.studio_scene_title.get(), "input": ""}
        for row in self.builder_rows:
            row["Favourite Scenes"] = ""
        self._populate_studio_tree()

    def _save_studio_history_state(self) -> None:
        if not getattr(self, "studio_history_entries", None):
            return
        state = {key: entry.get() for key, entry in self.studio_history_entries.items()}
        if hasattr(self, "studio_history_watches") and self.studio_history_watches.winfo_exists():
            state["watches"] = self.studio_history_watches.get("1.0", "end-1c")
        self.studio_watch_states[str(self.builder_selection)] = state

    def _load_studio_history_state(self) -> None:
        if not hasattr(self, "studio_history_entries"):
            return
        row = self.builder_rows[self.builder_selection]
        state = self.studio_watch_states.get(str(self.builder_selection), {})
        defaults = {"score": str(row.get("Score", "")).split("/")[0],
                    "episodes": str(row.get("Episodes", "")), "start": "", "end": ""}
        for key, entry in self.studio_history_entries.items():
            entry.delete(0, "end")
            entry.insert(0, state.get(key, defaults[key]))
        self.studio_history_watches.delete("1.0", "end")
        self.studio_history_watches.insert("1.0", state.get("watches", ""))
        self.studio_history_output.configure(state="normal")
        self.studio_history_output.delete("1.0", "end")
        self.studio_history_output.insert("1.0", str(row.get("History", "No information available.")))
        self.studio_history_output.configure(state="disabled")
        self._history_state_loaded = True

    def _apply_studio_history(self) -> None:
        if not self.builder_rows:
            messagebox.showinfo("No review draft", "Calculate the review table first.")
            return
        try:
            current = float(self.studio_history_entries["score"].get())
            episodes = int(self.studio_history_entries["episodes"].get())
            if episodes <= 0:
                raise ValueError("Episode count must be positive.")
            start = self.studio_history_entries["start"].get().strip()
            end = self.studio_history_entries["end"].get().strip()
            if not start or not end:
                raise ValueError("Enter both watch dates, or choose No history / clear.")
            days = core.calc_days(start, end)
            watches = []
            for line in self.studio_history_watches.get("1.0", "end-1c").splitlines():
                if line.strip():
                    score, date = [part.strip() for part in line.split(",", 1)]
                    watches.append((float(score), date))
            binge_factor = episodes / days
            if watches:
                factor, label = core.calculate_rewatchability(current, end, watches)
                rewatch = f"{label} [{factor:.2f}]"
            else:
                rewatch = "Rewatchability: Unknown"
            history = (
                f"{rewatch}\nWatches: {watches}\n"
                f"{core.bingeability(binge_factor)} ({binge_factor:.2f} episodes per day within time frame: {start} - {end})\n"
                f"Days spent: {days}\nNumber of rewatches: {len(watches)}"
            )
        except (ValueError, TypeError) as error:
            messagebox.showerror("Invalid watch history", str(error))
            return
        self.builder_rows[self.builder_selection]["History"] = history
        self._save_studio_history_state()
        self.studio_history_output.configure(state="normal")
        self.studio_history_output.delete("1.0", "end")
        self.studio_history_output.insert("1.0", history)
        self.studio_history_output.configure(state="disabled")
        self._populate_studio_tree()
        self._set_status(f"Watch history applied to {self.builder_rows[self.builder_selection]['Installment']}.")

    def _clear_studio_history(self) -> None:
        if not self.builder_rows:
            return
        self.builder_rows[self.builder_selection]["History"] = "No information available."
        for entry in self.studio_history_entries.values():
            entry.delete(0, "end")
        self.studio_history_watches.delete("1.0", "end")
        self._save_studio_history_state()
        self.studio_history_output.configure(state="normal")
        self.studio_history_output.delete("1.0", "end")
        self.studio_history_output.insert("1.0", "No information available.")
        self.studio_history_output.configure(state="disabled")
        self._populate_studio_tree()

    def _studio_table_text(self) -> str:
        self._capture_studio_ui()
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
        self._capture_studio_ui()
        title = self.studio_title.get().strip()
        if not title or title.startswith("e.g."):
            messagebox.showerror("Title required", "Enter the title for this review.")
            return
        if title in self.database and not messagebox.askyesno(
            "Title already exists", f"{title} is already in the archive. Append another record with the same title?"
        ):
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
        block = f"\n\nNAME: {title}\nRATING: {average}\n{core.render_review_table(self.builder_rows)}\n"
        try:
            with target.open("a", encoding="utf-8", newline="\n") as file:
                file.write(block)
        except OSError as error:
            messagebox.showerror("Database update failed", str(error))
            return
        self._set_status(f"Added {title} to {target.name}.")
        self.builder_rows = []
        self.builder_metadata = {}
        self.builder_boundaries = []
        self.builder_installment_types = []
        self._studio_loaded_row_index = None
        self.studio_inputs = {}
        self.studio_tag_text = ""
        self.studio_scene_state = {"title": "", "input": ""}
        self.load_database(target)
        self.builder_rows = []
        self.builder_metadata = {}
        self.builder_boundaries = []
        self.builder_installment_types = []
        self.studio_inputs = {}
        self.studio_tag_text = ""
        self.studio_scene_state = {"title": "", "input": ""}
        self.studio_watch_states = {}
        self._history_state_loaded = False

    def _build_music_files(self) -> None:
        self._page_intro("Music and file utilities", "Unicode-safe OST formatting and preview-first media renaming.")
        notebook = ttk.Notebook(self.content)
        notebook.pack(fill="both", expand=True)
        formatter = ttk.Frame(notebook, style="Panel.TFrame", padding=14)
        episode_rename = ttk.Frame(notebook, style="Panel.TFrame", padding=14)
        notebook.add(formatter, text="OST formatter")
        notebook.add(episode_rename, text="Episode file renamer")
        self._build_ost_formatter(formatter)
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
            if getattr(self, "music_plan_tree", None) is not None and self.music_plan_tree.winfo_exists():
                self._fill_plan_tree(self.music_plan_tree, [])
        else:
            self.episode_plan = []
            self._fill_plan_tree(self.episode_plan_tree, [])
        self._set_status(f"Renamed {count} file(s).")
        messagebox.showinfo("Rename complete", "\n".join(changes[:30]) + (f"\n…and {len(changes) - 30} more." if len(changes) > 30 else ""))

    def _build_review_tools(self) -> None:
        self._page_intro(
            "Review templates",
            "Review-specific tools now live inside Review Studio, beside the fields they populate. This page holds the standalone prompt generator.",
        )
        self._build_template_tool(self.content)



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
