"""Core parsing and utility functions for the Review Helper desktop app.

This module deliberately uses only the Python standard library. The legacy
TableAnimeFormatting.py file remains untouched for users who prefer its CLI.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime
from math import pow, sqrt
from pathlib import Path
import re
import unicodedata
from typing import Iterable, Sequence

HEADERS = [
    "Installment", "Score", "Episodes", "Ratings", "Arcs", "9+ Episodes",
    "10/10 Episodes", "Music", "Favourite Scenes", "Review", "History",
]
CATEGORIES = [
    "Main", "Story / Plot", "Non-Plot", "Humor", "Fan-service Toleration",
    "Dialogue", "World-building", "Characters", "Visuals", "Sound", "Enjoyment",
]
SHORT_CATEGORIES = ["main", "sp", "np", "humor", "fs", "dia", "wb", "char", "vis", "sound", "enj"]


class Track:
    def __init__(self, number: int, title: str, artist: str = "", duration: str = "",
                 views: str = "", rating: float | None = None) -> None:
        self.number = number
        self.title = title
        self.artist = artist
        self.duration = duration
        self.views = views
        self.rating = rating


class RenameItem:
    def __init__(self, source: Path, destination: Path, status: str = "Ready") -> None:
        self.source = source
        self.destination = destination
        self.status = status


def parse_number(value: object, default: float | None = None) -> float | None:
    if value is None:
        return default
    match = re.search(r"-?\d+(?:\.\d+)?", str(value).replace(",", "."))
    if not match:
        return default
    try:
        return float(match.group(0))
    except ValueError:
        return default


def _split_table_row(line: str, headers: Sequence[str]) -> list[str]:
    cells = [part.strip() for part in line.strip().strip("|").split("|")]
    expected = len(headers)
    if len(cells) > expected:
        try:
            review_index = list(headers).index("Review")
        except ValueError:
            review_index = max(0, expected - 2)
        cells = cells[:review_index] + [" | ".join(cells[review_index:len(cells) - 1])] + [cells[-1]]
    if len(cells) < expected:
        cells.extend([""] * (expected - len(cells)))
    return cells[:expected]


def parse_database_text(text: str) -> dict[str, list[dict[str, str]]]:
    database: dict[str, list[dict[str, str]]] = {}
    title: str | None = None
    headers: list[str] = []
    rows: list[dict[str, str]] = []
    current: dict[str, str] | None = None

    def finish_row() -> None:
        nonlocal current
        if current is not None:
            rows.append(current)
            current = None

    def finish_title() -> None:
        nonlocal rows
        finish_row()
        if title:
            database[title] = rows
        rows = []

    for raw_line in text.splitlines():
        stripped = raw_line.rstrip("\r\n").strip()
        if stripped.startswith("NAME:"):
            finish_title()
            title = stripped.split(":", 1)[1].strip()
            headers = []
            continue
        if not title or not stripped or stripped.startswith("RATING:"):
            continue
        if stripped.startswith("+") and stripped.endswith("+"):
            finish_row()
            continue
        if "Installment" in stripped and stripped.startswith("|"):
            finish_row()
            headers = _split_table_row(stripped, HEADERS)
            continue
        if "|" not in stripped or not headers:
            continue

        cells = _split_table_row(stripped, headers)
        if cells[0].strip():
            finish_row()
            current = {headers[i]: cells[i] for i in range(len(headers))}
        elif current is not None:
            for i, key in enumerate(headers):
                value = cells[i].strip()
                if value:
                    old = current.get(key, "").rstrip()
                    current[key] = f"{old}\\n{value}".strip() if old else value

    finish_title()
    return database


def load_database(path: str | Path) -> dict[str, list[dict[str, str]]]:
    return parse_database_text(Path(path).read_text(encoding="utf-8-sig"))


def average_row(rows: Sequence[dict[str, str]]) -> dict[str, str] | None:
    for row in rows:
        if row.get("Installment", "").strip().casefold() == "average":
            return row
    return rows[-1] if rows else None


def library_summary(database: dict[str, list[dict[str, str]]]) -> list[dict[str, object]]:
    result: list[dict[str, object]] = []
    for title, rows in database.items():
        avg = average_row(rows)
        score = parse_number((avg or {}).get("Score"))
        status = "Dropped" if "[DROPPED]" in title.upper() else "Completed"
        result.append({
            "title": title,
            "score": score,
            "status": status,
            "installments": max(0, len(rows) - (1 if avg and avg.get("Installment", "").casefold() == "average" else 0)),
            "rows": rows,
        })
    result.sort(key=lambda item: (item["score"] is None, -(item["score"] or 0), str(item["title"]).casefold()))
    return result


def search_database(database: dict[str, list[dict[str, str]]], query: str,
                    fields: Sequence[str] | None = None) -> list[tuple[str, dict[str, str]]]:
    needle = query.strip().casefold()
    results: list[tuple[str, dict[str, str]]] = []
    if not needle:
        return results
    searchable = list(fields) if fields else HEADERS
    for title, rows in database.items():
        if needle in title.casefold():
            results.extend((title, row) for row in rows)
            continue
        for row in rows:
            haystack = " ".join(str(row.get(key, "")) for key in searchable).casefold()
            if needle in haystack:
                results.append((title, row))
    return results


def find_shows_by_score(database: dict[str, list[dict[str, str]]],
                        target_score: float, threshold: float = 1.0) -> list[tuple[str, str, float]]:
    matches: list[tuple[str, str, float]] = []
    for title, rows in database.items():
        for row in rows:
            score = parse_number(row.get("Score"))
            if score is not None and row.get("Installment", "").strip().casefold() == "average":
                if abs(score - target_score) <= threshold:
                    matches.append((title, "Average", score))
    return sorted(matches, key=lambda item: (abs(item[2] - target_score), -item[2], item[0].casefold()))


def restore_escaped_newlines(value: object) -> str:
    """Turn literal backslash-n archive markers into real display newlines."""
    text = str(value if value is not None else "")
    return (text.replace("\r\n", "\n").replace("\r", "\n")
                .replace("\\r\\n", "\n").replace("\\n", "\n"))


def parse_review_categories(text: str) -> dict[str, dict[str, float]]:
    """Parse category scores from both modern and legacy review formats.

    Older archive entries use either "Category: 8.5 / 10" or
    "Category - 8.5/10". Fixed-width database rows store line breaks as
    literal backslash-n markers; normalize those before matching.
    """
    normalized = restore_escaped_newlines(text)
    heading_re = re.compile(
        r"===\s*(Season|Movie|OVA)\s+(\d+)(?:\s+(Part)\s+(\d+))?[^=]*===",
        re.I,
    )
    aliases = {
        "humour": "Humor",
        "non plot": "Non-Plot",
        "nonplot": "Non-Plot",
        "worldbuilding": "World-building",
        "world building": "World-building",
        "fan service toleration": "Fan-service Toleration",
        "fanservice toleration": "Fan-service Toleration",
    }
    category_patterns = [
        r"Story\s*/\s*Plot",
        r"Non[- ]?Plot",
        r"Humou?r",
        r"Fan[- ]?service\s+Toleration",
        r"World[- ]?building",
    ]
    covered = {"story / plot", "non-plot", "humor", "fan-service toleration", "world-building"}
    category_patterns.extend(
        re.escape(category) for category in sorted(CATEGORIES, key=len, reverse=True)
        if category.casefold() not in covered
    )
    score_re = re.compile(
        r"(?<![A-Za-z])(?P<category>" + "|".join(category_patterns) +
        r")\s*(?::|[-–—])\s*(?P<score>\d+(?:\.\d+)?)\s*/\s*10\b",
        re.I,
    )
    headings = list(heading_re.finditer(normalized))
    sections: dict[str, dict[str, float]] = {}
    for match in score_re.finditer(normalized):
        heading = next(
            (candidate for candidate in reversed(headings) if candidate.start() <= match.start()),
            None,
        )
        section = (
            f"{heading.group(1).title()} {heading.group(2)}"
            + (f" Part {heading.group(4)}" if heading.group(4) else "")
            if heading else "Overall"
        )
        raw_category = re.sub(r"\s+", " ", match.group("category").casefold()).strip()
        canonical = next(
            (category for category in CATEGORIES if category.casefold() == raw_category),
            aliases.get(raw_category, match.group("category")),
        )
        sections.setdefault(section, {})[canonical] = float(match.group("score"))
    return sections
def compare_review_categories(old_review: str, new_review: str,
                              tolerance: float = 1.0) -> list[dict[str, object]]:
    old = parse_review_categories(old_review)
    new = parse_review_categories(new_review)
    differences: list[dict[str, object]] = []
    for section, new_values in new.items():
        for category, new_score in new_values.items():
            if category not in old.get(section, {}):
                continue
            old_score = old[section][category]
            delta = round(new_score - old_score, 2)
            if abs(delta) <= tolerance:
                differences.append({
                    "section": section, "category": category, "old": old_score,
                    "new": new_score, "delta": delta,
                })
    return differences


def find_similar_review_matches(
    database: dict[str, list[dict[str, str]]],
    new_review: str,
    tolerance: float = 1.0,
    exclude_title: str | None = None,
) -> list[dict[str, object]]:
    """Search every Average review and return all category matches within tolerance."""
    new_scores = parse_review_categories(new_review)
    if not new_scores:
        return []
    matches: list[dict[str, object]] = []
    for title, rows in database.items():
        if exclude_title and title.casefold() == exclude_title.casefold():
            continue
        average = next(
            (row for row in rows if row.get("Installment", "").strip().casefold() == "average"),
            None,
        )
        if not average:
            continue
        old_scores = parse_review_categories(average.get("Review", ""))
        for section, categories in new_scores.items():
            for category, new_score in categories.items():
                old_score = old_scores.get(section, {}).get(category)
                if old_score is None:
                    continue
                delta = round(new_score - old_score, 2)
                if abs(delta) <= tolerance:
                    matches.append({
                        "title": title,
                        "section": section,
                        "category": category,
                        "old": old_score,
                        "new": new_score,
                        "delta": delta,
                    })
    matches.sort(key=lambda row: (
        str(row["title"]).casefold(),
        str(row["section"]),
        abs(float(row["delta"])),
        str(row["category"]),
    ))
    return matches

def parse_episode_tags(text: str) -> tuple[dict[int, dict[str, tuple[int, int]]], Counter[str]]:
    episode_data: dict[int, dict[str, tuple[int, int]]] = defaultdict(dict)
    mvp_counts: Counter[str] = Counter()
    for raw in text.splitlines():
        line = raw.strip()
        episode_match = re.match(r"asps(\d+)\s*:\s*(.*)", line, re.I)
        if episode_match:
            number = int(episode_match.group(1))
            for token in episode_match.group(2).split(","):
                match = re.match(r"\s*([a-zA-Z]+)\s*([+\-]+)", token)
                if not match:
                    continue
                category = match.group(1).lower()
                if category in SHORT_CATEGORIES:
                    marks = match.group(2)
                    previous_positive, previous_negative = episode_data[number].get(category, (0, 0))
                    episode_data[number][category] = (
                        previous_positive + marks.count("+"),
                        previous_negative + marks.count("-"),
                    )
            continue
        mvp_match = re.match(r"mvp\d+\s*:\s*(.*)", line, re.I)
        if mvp_match:
            mvp_counts.update(name.strip() for name in mvp_match.group(1).split(".") if name.strip())
    return dict(episode_data), mvp_counts


def summarize_episode_tags_by_segments(
    text: str,
    boundaries: Sequence[int],
    installment_names: Sequence[str],
) -> list[dict[str, object]]:
    """Aggregate aspsN tags and mvpN names independently for each installment.

    Boundaries use the score-builder convention (0, cumulative episode counts).
    Episode tags are one-based and therefore map to range start+1 .. end.
    """
    points = [int(point) for point in boundaries]
    if len(points) != len(installment_names) + 1 or not points:
        return []
    episode_data, _ = parse_episode_tags(text)
    mvp_by_episode: dict[int, list[str]] = defaultdict(list)
    for line in text.splitlines():
        match = re.match(r"\s*mvp(\d+)\s*:\s*(.*)", line, re.I)
        if match:
            mvp_by_episode[int(match.group(1))].extend(
                name.strip() for name in match.group(2).split(".") if name.strip()
            )
    result: list[dict[str, object]] = []
    for index, name in enumerate(installment_names):
        first_episode = points[index] + 1
        last_episode = points[index + 1]
        category_totals = {category: [0, 0] for category in SHORT_CATEGORIES}
        tagged_episodes = 0
        mvps: Counter[str] = Counter()
        for episode in range(first_episode, last_episode + 1):
            values = episode_data.get(episode, {})
            if values:
                tagged_episodes += 1
            for category, (positive, negative) in values.items():
                category_totals[category][0] += positive
                category_totals[category][1] += negative
            mvps.update(mvp_by_episode.get(episode, []))
        result.append({
            "installment": name,
            "range": (first_episode, last_episode),
            "tagged_episodes": tagged_episodes,
            "categories": category_totals,
            "mvps": mvps,
        })
    return result


def arc_mvp_summary(text: str, start_episode: int, end_episode: int, limit: int = 5) -> list[tuple[str, int]]:
    if start_episode < 1 or end_episode < start_episode:
        raise ValueError("Enter a valid inclusive episode range.")
    counts: Counter[str] = Counter()
    for line in text.splitlines():
        match = re.match(r"mvp(\d+)\s*:\s*(.*)", line.strip(), re.I)
        if not match:
            continue
        episode = int(match.group(1))
        if start_episode <= episode <= end_episode:
            counts.update(name.strip() for name in match.group(2).split(".") if name.strip())
    return counts.most_common(limit)


def _format_count(plus: int, minus: int) -> str:
    if plus == 0 and minus == 0:
        return "/"
    if plus == 0:
        return f"/{minus}"
    if minus == 0:
        return f"{plus}/"
    return f"{plus}/{minus}"


def build_aspects_table_rows(
    text: str,
    boundaries: Sequence[int],
    installment_names: Sequence[str],
) -> list[tuple[str, tuple[str, ...]]]:
    """Return display-ready ASPS rows for a real multi-column table widget.

    Each tuple contains a row tag (section, episode, or total) and one value
    for Episode plus each SHORT_CATEGORIES column. Every episode in the
    installment range is shown, including episodes without any marks.
    """
    points = [int(point) for point in boundaries]
    if len(points) != len(installment_names) + 1 or not points:
        return []
    episode_data, _ = parse_episode_tags(text)
    rows: list[tuple[str, tuple[str, ...]]] = []
    for index, name in enumerate(installment_names):
        first_episode, last_episode = points[index] + 1, points[index + 1]
        rows.append((
            "section",
            (f"{name} · episodes {first_episode}–{last_episode}", *("" for _ in SHORT_CATEGORIES)),
        ))
        totals = {category: [0, 0] for category in SHORT_CATEGORIES}
        for episode in range(first_episode, last_episode + 1):
            values = episode_data.get(episode, {})
            cells = []
            for category in SHORT_CATEGORIES:
                positive, negative = values.get(category, (0, 0))
                totals[category][0] += positive
                totals[category][1] += negative
                cells.append(_format_count(positive, negative))
            rows.append(("episode", (f"asps{episode}", *cells)))
        rows.append((
            "total",
            ("OVR", *(_format_count(*totals[category]) for category in SHORT_CATEGORIES)),
        ))
    return rows


def extract_episode_tags_from_reviews(review_texts: Sequence[str]) -> str:
    """Extract aspsN and mvpN markers embedded in installment review drafts.

    The Review tab is the source of truth. Markers are gathered across all
    installment reviews, sorted by global episode number, and emitted as
    aspsN then mvpN lines so analysis and Arc prompts need no second paste.
    """
    by_episode: dict[int, dict[str, list[str]]] = defaultdict(lambda: {"asps": [], "mvp": []})
    marker_re = re.compile(r"^\s*(asps|mvp)\s*(\d+)\s*:\s*(.*)$", re.I)
    for review in review_texts:
        normalized = restore_escaped_newlines(review)
        for line in normalized.splitlines():
            match = marker_re.match(line)
            if not match:
                continue
            kind = match.group(1).casefold()
            episode = int(match.group(2))
            content = match.group(3).strip()
            by_episode[episode][kind].append(f"{kind}{episode}: {content}")
    output: list[str] = []
    for episode in sorted(by_episode):
        output.extend(by_episode[episode]["asps"])
        output.extend(by_episode[episode]["mvp"])
    return "\n".join(output)


def format_favourite_scenes_unified(scenes_text: str) -> str:
    """Format a multi-season scene list as one compact, season-aware value."""
    entries = [
        part.strip()
        for part in re.split(r",\s*(?=(?:s|ova|mov)\d)", scenes_text.strip(), flags=re.I)
        if part.strip()
    ]
    formatted: list[str] = []
    pattern = re.compile(
        r"(s\d+(?:p\d+)?e\d+|ova\d+e\d+|mov\d+e\d+)\s*-\s*(\d{1,2}:\d{2})\s*\{([^{}]+)\}",
        re.I,
    )
    for entry in entries:
        match = pattern.fullmatch(entry)
        if not match:
            raise ValueError(f"Could not parse scene entry: {entry}")
        formatted.append(
            f"{match.group(1).lower()} - {match.group(2)} {{{match.group(3).strip()}}}"
        )
    return ", ".join(formatted)


def format_aspects_table(
    text: str,
    boundaries: Sequence[int],
    installment_names: Sequence[str],
) -> str:
    """Recreate the legacy preliminary per-installment ASPS table."""
    points = [int(point) for point in boundaries]
    if len(points) != len(installment_names) + 1 or not points:
        return "Enter valid installment boundaries to build the aspects table."
    episode_data, _ = parse_episode_tags(text)
    headers = ["Episode", *SHORT_CATEGORIES]
    sections: list[str] = []
    for index, name in enumerate(installment_names):
        first_episode, last_episode = points[index] + 1, points[index + 1]
        episode_numbers = [
            episode for episode in sorted(episode_data)
            if first_episode <= episode <= last_episode
        ]
        if not episode_numbers:
            continue
        sections.append(f"{name} (episodes {first_episode}–{last_episode})")
        sections.append(" | ".join(headers))
        totals = {category: [0, 0] for category in SHORT_CATEGORIES}
        for episode in episode_numbers:
            values = episode_data[episode]
            row = [f"asps{episode}"]
            for category in SHORT_CATEGORIES:
                positive, negative = values.get(category, (0, 0))
                totals[category][0] += positive
                totals[category][1] += negative
                row.append(_format_count(positive, negative))
            sections.append(" | ".join(row))
        sections.append(" | ".join([
            "OVR", *(_format_count(*totals[category]) for category in SHORT_CATEGORIES)
        ]))
        sections.append("")
    return "\n".join(sections).rstrip() if sections else (
        "No ASPS markers found. Paste aspsN: category++-, category+, etc. in Episode tags & MVPs."
    )


def format_arc_section(
    name: str,
    start_episode: int,
    end_episode: int,
    official_rating: float,
    preliminary_average: float,
    official_mvp: str,
    episode_tags: str = "",
    notes: str = "",
) -> str:
    """Format one arc using the legacy heading, preliminary score, and MVP prompts."""
    mvp_summary = arc_mvp_summary(episode_tags, start_episode, end_episode)
    counted_mvps = ", ".join(f"{person}: {count}" for person, count in mvp_summary) or "None."
    lines = [
        f"=== {name} ({start_episode} - {end_episode}): {official_rating:.2f}/10 "
        f"(AVG: {preliminary_average:.2f}) ===",
        f"Official MVP of the arc: {official_mvp.strip() or 'Not specified'}.",
        f"MVPs of the arc: {counted_mvps}",
    ]
    if notes.strip():
        lines.extend(["", notes.strip()])
    return "\n".join(lines)


def music_average(
    installment_rows: Sequence[dict[str, object]],
    total_tracks: int | None = None,
    composers: str = "",
) -> str:
    """Build the Average music cell from qualifying installment track lists."""
    worthy_count = 0
    any_worthy = False
    for row in installment_rows:
        value = str(row.get("Music", "")).strip()
        explicit_status = row.get("Music Worthy")
        is_worthy = (
            bool(explicit_status)
            if explicit_status is not None
            else bool(value and value.casefold() not in {
                "unworthy.", "unworthy", "no information available."
            })
        )
        if not is_worthy:
            continue
        any_worthy = True
        worthy_count += sum(
            1 for line in value.splitlines()
            if line.strip() and line.strip().casefold() not in {
                "unworthy.", "unworthy", "worth checking out."
            }
        )
    if not any_worthy:
        return "Unworthy.\nComposers: Irrelevant."
    composer_text = composers.strip() or "Not entered."
    if total_tracks is None or total_tracks <= 0:
        summary = f"{worthy_count} worthy tracks."
    else:
        percentage = round(worthy_count / total_tracks * 100, 2)
        summary = f"{worthy_count}/{total_tracks} worthy, or {percentage:.2f}%."
    return f"{summary}\nComposers: {composer_text}"


def format_favourite_scenes(show_name: str, scenes_text: str) -> tuple[str, dict[str, str], str]:
    """Format the legacy shorthand scene entries and group them by installment.

    Accepted forms include s1e2, s1p2e3, ova1e1, and mov1e1, followed by
    ' - HH:MM {GRADE}'. The returned tuple is (full scene list, grouped table
    values, compact overall favourite-scenes value).
    """
    roman = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X",
             "XI", "XII", "XIII", "XIV", "XV", "XVI", "XVII", "XVIII", "XIX", "XX"]
    grouped: dict[str, list[str]] = defaultdict(list)
    formatted: list[str] = []
    overall: list[str] = []
    if not show_name.strip():
        raise ValueError("Enter a title before formatting scenes.")
    for raw in [part.strip() for part in re.split(r",\s*(?=(?:s|ova|mov)\d)", scenes_text.strip(), flags=re.I) if part.strip()]:
        match = re.fullmatch(
            r"(s(\d+)(?:p(\d+))?e(\d+)|ova(\d+)e(\d+)|mov(\d+)e(\d+))\s*-\s*(\d{1,2}:\d{2})\s*\{([^{}]+)\}",
            raw, re.I,
        )
        if not match:
            raise ValueError(f"Could not parse scene entry: {raw}")
        token = match.group(1).lower()
        timecode, grade = match.group(9), match.group(10).strip()
        if token.startswith("ova"):
            kind, season, episode = "OVA", int(match.group(5)), int(match.group(6))
            installment = f"OVA {season}"
            full = f"{show_name} OVA {roman[season - 1] if 1 <= season <= len(roman) else season} - Episode {episode} - {timecode} {{{grade}}}"
        elif token.startswith("mov"):
            kind, season, episode = "Movie", int(match.group(7)), int(match.group(8))
            installment = f"Movie {season}"
            full = f"{show_name} Movie {roman[season - 1] if 1 <= season <= len(roman) else season} - Episode {episode} - {timecode} {{{grade}}}"
        else:
            season, part, episode = int(match.group(2)), match.group(3), int(match.group(4))
            if part:
                installment = f"Season {season} Part {int(part)}"
                full = f"{show_name} {roman[season - 1] if 1 <= season <= len(roman) else season} P{int(part)} - Episode {episode} - {timecode} {{{grade}}}"
            else:
                installment = f"Season {season}"
                full = f"{show_name} {roman[season - 1] if 1 <= season <= len(roman) else season} - Episode {episode} - {timecode} {{{grade}}}"
        clean = f"e{episode} - {timecode}"
        grouped[installment].append(clean)
        if grade.upper() != "X":
            overall.append(clean)
            formatted.append(full)
    return "\n".join(formatted), {key: ", ".join(values) for key, values in grouped.items()}, ", ".join(overall)


def review_template(start_episode: int, episode_count: int) -> str:
    lines: list[str] = []
    for episode in range(start_episode, start_episode + episode_count):
        lines.extend([f"{{{episode - start_episode + 1}}}", f"mvp{episode}: ", f"asps{episode}: "])
    lines.extend(["", "|| Average Review Format ||", "=== Season 1 ==="])
    lines.extend(f"{category}: " for category in CATEGORIES)
    return "\n".join(lines)


def bingeability(episodes_per_day: float) -> str:
    if episodes_per_day < 0.1:
        label = "Non-existent"
    elif episodes_per_day <= 1:
        label = "Extremely Low"
    elif episodes_per_day <= 1.9:
        label = "Low"
    elif episodes_per_day < 3.5:
        label = "Moderate"
    elif episodes_per_day <= 5:
        label = "High"
    elif episodes_per_day < 8:
        label = "Extremely High"
    else:
        label = "Ludicrous"
    return f"Bingeability: {label}"


def calculate_rewatchability(newest_score: float, current_end: str,
                              watches: Sequence[tuple[float, str]]) -> tuple[float, str]:
    """Preserve the legacy time-weighted rewatchability equation with date guards."""
    if not watches:
        return 0.0, "Rewatchability: Unknown"
    end_date = datetime.strptime(current_end, "%d/%m/%Y")
    scores = [float(score) for score, _ in watches]
    dates = [datetime.strptime(date, "%d/%m/%Y") for _, date in watches]
    gaps = [(end_date - date).days for date in dates]
    if any(gap < 0 for gap in gaps):
        raise ValueError("A prior watch date cannot be later than the current end date.")
    # The original formula used 500 / days as its time-decay multiplier.
    penalties = [500 / max(1, gap) for gap in gaps]
    diffs = [newest_score - score for score in scores]
    weighted_diffs = [diff * penalty for diff, penalty in zip(diffs, penalties)]
    rewatch_weights = [
        pow(index, 0.5 if diff < 0 else 0.75)
        for index, diff in enumerate(diffs, start=1)
    ]
    exp_weighted_diffs = [
        weighted * weight for weighted, weight in zip(weighted_diffs, rewatch_weights)
    ]
    stability_values = [
        pow(abs(diff), penalty)
        for diff, penalty in zip(diffs, penalties + [1])
    ]
    stability_average = sum(stability_values) / len(stability_values) if stability_values else 0
    consistency_bonus = (
        0.18 * (len(scores) + 1) / pow(stability_average, 1.5)
        if stability_average > 0 else 0
    )
    high_score_bonus = 0
    if any(score >= 8 for score in scores + [newest_score]):
        high_score_bonus = sum(
            (pow(3, score) / 27000) * penalty
            for score, penalty in zip(scores + [newest_score], penalties + [1])
        )
        high_score_bonus /= pow(len(scores) + 1, 0.5)
    if newest_score < 8:
        high_score_bonus /= 2
    factor = sum(exp_weighted_diffs) + consistency_bonus + high_score_bonus
    if factor <= -4:
        label = "None"
    elif factor <= -1:
        label = "Low"
    elif factor <= 1:
        label = "Moderate"
    elif factor <= 4:
        label = "High"
    elif factor < 8:
        label = "Extremely High"
    else:
        label = "Infinite"
    return round(factor, 2), f"Rewatchability: {label}"


def calc_days(start_date: str, end_date: str) -> int:
    start = datetime.strptime(start_date, "%d/%m/%Y").date()
    end = datetime.strptime(end_date, "%d/%m/%Y").date()
    if end < start:
        raise ValueError("End date cannot be earlier than start date.")
    return (end - start).days + 1


def parse_ost_mapping(text: str) -> dict[float, tuple[str, str]]:
    mapping: dict[float, tuple[str, str]] = {}
    pattern = re.compile(r"^\s*OST\s+(\d+(?:\.\d+)?)\s*:\s*(.+?)\s*-\s*([\d.]+)\s*/\s*10\s*$", re.I)
    for line in text.splitlines():
        match = pattern.match(line)
        if match:
            mapping[float(match.group(1))] = (re.sub(r'["/:]+', "-", match.group(2)).strip(), match.group(3).strip())
    return mapping


def music_renames(folder: str | Path, mapping_text: str, mode: str) -> tuple[list[RenameItem], list[str]]:
    directory = Path(folder)
    if not directory.is_dir():
        raise ValueError("Choose an existing media folder.")
    mapping = parse_ost_mapping(mapping_text)
    if not mapping:
        raise ValueError("No valid OST lines found. Expected: OST 3 : Title - 7.75/10")
    files = sorted(
        (path for path in directory.iterdir() if path.is_file() and path.suffix.casefold() in {".flac", ".mp3"}),
        key=lambda path: path.name.casefold(),
    )
    if not files:
        raise ValueError("No .flac or .mp3 files found in that folder.")
    pairs: list[tuple[Path, Path]] = []
    warnings: list[str] = []
    if mode.casefold().startswith("solo"):
        if len(files) != len(mapping):
            warnings.append(f"{len(files)} audio files but {len(mapping)} OST entries; only matching pairs are previewed.")
        for old, (track, (title, rating)) in zip(files, mapping.items()):
            suffix = old.suffix.lower()
            rate = rating[:-2] if rating.endswith(".0") else rating
            if rate.endswith("5") and len(rate) < 4:
                rate += "0"
            number = f"{int(track):02d}" if track.is_integer() else f"{track:.1f}"
            pairs.append((old, old.with_name(f"[{rate}] {title}, #{number}{suffix}")))
    elif mode.casefold().startswith("co"):
        for old in files:
            match = re.match(r"^(\d+)", old.name)
            if not match:
                continue
            track = int(match.group(1))
            if track not in mapping:
                continue
            title, rating = mapping[track]
            rate = rating[:-2] if rating.endswith(".0") else rating
            if rate.endswith("5") and len(rate) < 4:
                rate += "0"
            pairs.append((old, old.with_name(f"[{rate}] {title}, #{track:02d}{old.suffix.lower()}")))
    else:
        raise ValueError("Select Solo Mission or Co-op Replay.")
    return _mark_rename_conflicts(pairs), warnings


def episode_renames(folder: str | Path, show_name: str, season_number: int,
                    subtitle_language: str = "", style: str = "Show [1x01]") -> list[RenameItem]:
    directory = Path(folder)
    if not directory.is_dir():
        raise ValueError("Choose an existing folder.")
    safe_name = re.sub(r'[<>:"/\\|?*]+', "-", show_name).strip()
    if not safe_name:
        raise ValueError("Enter a show name.")
    if season_number < 1:
        raise ValueError("Season number must be at least 1.")
    items = sorted((path for path in directory.iterdir() if path.is_file()), key=lambda path: path.name.casefold())
    result: list[tuple[Path, Path]] = []
    video_index = subtitle_index = 1
    for old in items:
        suffix = old.suffix.casefold()
        if suffix not in {".mkv", ".mp4", ".srt"}:
            continue
        if style.startswith("Sequential"):
            index = video_index if suffix in {".mkv", ".mp4"} else subtitle_index
            new_name = f"{safe_name}S{season_number}E{index}{old.suffix}"
        elif suffix == ".srt":
            prefix = f"[{subtitle_language}] " if subtitle_language.strip() else ""
            new_name = f"{prefix}{safe_name} [{season_number}x{subtitle_index:02d}]{old.suffix}"
        else:
            new_name = f"{safe_name} [{season_number}x{video_index:02d}]{old.suffix}"
        result.append((old, old.with_name(new_name)))
        if suffix in {".mkv", ".mp4"}:
            video_index += 1
        else:
            subtitle_index += 1
    if not result:
        raise ValueError("No .mkv, .mp4, or .srt files found.")
    return _mark_rename_conflicts(result)


def _mark_rename_conflicts(pairs: Sequence[tuple[Path, Path]]) -> list[RenameItem]:
    source_set = {source.resolve() for source, _ in pairs}
    destinations: Counter[str] = Counter(str(dest.resolve()).casefold() for _, dest in pairs)
    result: list[RenameItem] = []
    for source, destination in pairs:
        if destinations[str(destination.resolve()).casefold()] > 1:
            status = "Conflict: duplicate destination"
        elif destination.exists() and destination.resolve() not in source_set:
            status = "Skipped: destination exists"
        elif source.resolve() == destination.resolve():
            status = "No change"
        else:
            status = "Ready"
        result.append(RenameItem(source, destination, status))
    return result


def apply_rename_plan(items: Sequence[RenameItem]) -> tuple[int, list[str]]:
    ready = [item for item in items if item.status == "Ready"]
    if not ready:
        return 0, ["No conflict-free renames to apply."]
    ready_sources = {item.source.resolve() for item in ready}
    for item in ready:
        if item.destination.exists() and item.destination.resolve() not in ready_sources:
            raise FileExistsError(f"Destination already exists: {item.destination}")
    staged: list[tuple[Path, Path, Path]] = []
    try:
        for index, item in enumerate(ready):
            temporary = item.source.with_name(f".{item.source.name}.review-helper-tmp-{index}")
            if temporary.exists():
                raise FileExistsError(f"Temporary path already exists: {temporary}")
            item.source.rename(temporary)
            staged.append((item.source, temporary, item.destination))
        for _, temporary, destination in staged:
            temporary.rename(destination)
    except Exception:
        for original, temporary, destination in reversed(staged):
            if temporary.exists():
                temporary.rename(original)
            elif destination.exists() and not original.exists():
                destination.rename(original)
        raise
    return len(staged), [f"{old.name} → {new.name}" for old, _, new in staged]


def _char_width(char: str) -> int:
    if unicodedata.combining(char):
        return 0
    return 2 if unicodedata.east_asian_width(char) in {"W", "F"} else 1


def display_width(value: str) -> int:
    return sum(_char_width(char) for char in value)


def _wrap_display(value: object, width: int) -> list[str]:
    text = str(value if value is not None else "").replace("\r\n", "\n").replace("\r", "\n")
    result: list[str] = []
    for paragraph in text.split("\n"):
        if paragraph == "":
            result.append("")
            continue
        words = paragraph.split()
        line = ""
        for word in words:
            if not line:
                line = word
            elif display_width(line) + 1 + display_width(word) <= width:
                line += " " + word
            else:
                result.append(line)
                line = word
            while display_width(line) > width:
                piece = ""
                rest = ""
                for char in line:
                    if display_width(piece + char) <= width:
                        piece += char
                    else:
                        rest += char
                if piece:
                    result.append(piece)
                line = rest
                if not line:
                    break
        if line or not words:
            result.append(line)
    return result or [""]


def render_review_table(rows: Sequence[dict[str, object]], review_width: int = 230) -> str:
    widths = [15, 8, 10, 72, 32, 18, 18, 26, 57, review_width, 30]
    border = "+" + "+".join("-" * (width + 2) for width in widths) + "+"
    output = [border]
    header_cells = [_wrap_display(label, width)[0] for label, width in zip(HEADERS, widths)]
    output.append("|" + "|".join(" " + cell + " " * (width - display_width(cell) + 1) for cell, width in zip(header_cells, widths)) + "|")
    output.append(border.replace("-", "="))
    for row in rows:
        wrapped = [_wrap_display(row.get(key, ""), width) for key, width in zip(HEADERS, widths)]
        height = max(len(cell) for cell in wrapped)
        for line_index in range(height):
            cells = []
            for cell_lines, width in zip(wrapped, widths):
                value = cell_lines[line_index] if line_index < len(cell_lines) else ""
                cells.append(" " + value + " " * (width - display_width(value) + 1))
            output.append("|" + "|".join(cells) + "|")
        output.append(border)
    return "\n".join(output)


def build_review_rows(episode_scores: Sequence[float], boundaries: Sequence[int],
                      installment_types: Sequence[str] | None = None,
                      manual_scores: Sequence[float] | None = None) -> tuple[list[dict[str, object]], dict[str, object]]:
    scores = [float(score) for score in episode_scores]
    if not scores:
        raise ValueError("Paste at least one episode score.")
    points = [int(point) for point in boundaries]
    if len(points) < 2 or points[0] != 0 or points[-1] != len(scores):
        raise ValueError(f"Boundaries must start at 0 and end at {len(scores)}.")
    if any(a >= b for a, b in zip(points, points[1:])):
        raise ValueError("Boundaries must be strictly increasing.")
    segment_count = len(points) - 1
    types = list(installment_types or [])
    if not types:
        types = ["Season"] * segment_count
    if len(types) != segment_count:
        raise ValueError(f"Enter {segment_count} installment types.")
    overrides = list(manual_scores or [])
    if overrides and len(overrides) != segment_count:
        raise ValueError(f"Enter {segment_count} manual installment scores, or leave them blank.")

    rows: list[dict[str, object]] = []
    weighted_sum = 0.0
    total_9 = total_10 = 0
    season_count = ova_count = movie_count = 0
    for index, (start, end) in enumerate(zip(points, points[1:])):
        part = scores[start:end]
        mean = sum(part) / len(part)
        rounded_mean = round(mean, 2)
        deviation = round(sqrt(sum((value - mean) ** 2 for value in part) / len(part)), 2)
        kind = types[index].strip()
        if "Part" in kind:
            match = re.search(r"Season\s*(\d+)\s*Part\s*(\d+)", kind, re.I)
            if match:
                season_count = max(season_count, int(match.group(1)))
                installment = f"Season {match.group(1)} Part {match.group(2)}"
            else:
                installment = kind
        elif kind.casefold().startswith("season"):
            season_count += 1
            installment = f"Season {season_count}"
        elif kind.casefold() == "ova":
            ova_count += 1
            installment = f"OVA {ova_count}"
        elif kind.casefold() == "movie":
            movie_count += 1
            installment = f"Movie {movie_count}"
        else:
            installment = kind or f"Installment {index + 1}"
        chosen_score = overrides[index] if overrides else rounded_mean
        nine_plus = [i + 1 for i, value in enumerate(part) if value >= 9]
        tens = [i + 1 for i, value in enumerate(part) if value == 10]
        total_9 += len(nine_plus)
        total_10 += len(tens)
        count = len(part)
        weighted_sum += chosen_score * count
        rows.append({
            "Installment": installment,
            "Score": f"{chosen_score:.2f}/10",
            "Episodes": count,
            "Ratings": f"{rounded_mean}, {part}\n+-{deviation}p",
            "Arcs": "",
            "9+ Episodes": str(nine_plus),
            "10/10 Episodes": str(tens),
            "Music": "Unworthy.",
            "Favourite Scenes": "",
            "Review": "",
            "History": "No information available.",
        })
    total = len(scores)
    weighted_average = round(sum(scores) / total, 2)
    user_average = round(weighted_sum / total, 2)
    metadata = {
        "episode_count": total, "weighted_average": weighted_average, "user_average": user_average,
        "nine_plus": total_9, "ten": total_10,
        "nine_plus_percent": round(total_9 / total * 100),
        "ten_percent": round(total_10 / total * 100),
    }
    rows.append({
        "Installment": "Average", "Score": f"{user_average:.2f}/10", "Episodes": total,
        "Ratings": f"{weighted_average}/10", "Arcs": "",
        "9+ Episodes": f"{total_9}/{total} ({metadata['nine_plus_percent']}%)",
        "10/10 Episodes": f"{total_10}/{total} ({metadata['ten_percent']}%)",
        "Music": "Unworthy.", "Favourite Scenes": "", "Review": "",
        "History": "No information available.",
    })
    return rows, metadata


def parse_music_list(text: str, platform: str = "YouTube", words_to_remove: Iterable[str] = (),
                     strip_track_numbers: bool = False) -> tuple[list[Track], list[str]]:
    mode = platform.casefold()
    lines = [line.rstrip("\r\n") for line in text.splitlines()]
    try:
        separator = lines.index("---")
    except ValueError as error:
        raise ValueError("The music list needs a line containing three dashes (---) before the ratings.") from error
    details, ratings_text = lines[:separator], lines[separator + 1:]
    tracks: list[Track] = []
    warnings: list[str] = []
    index = 0
    while index < len(details):
        if not details[index].strip():
            index += 1
            continue
        try:
            if mode.startswith("youtube") or mode == "y":
                number = int(details[index].strip())
                if index + 3 >= len(details):
                    raise ValueError("incomplete YouTube track block")
                duration, title, artist = details[index + 1:index + 4]
                tracks.append(Track(number, title.strip(), artist.strip(), duration.strip()))
                index += 4
            elif mode.startswith("spotify") or mode == "s":
                number = int(details[index].strip())
                if index + 2 >= len(details):
                    raise ValueError("incomplete Spotify track block")
                title, views = details[index + 1:index + 3]
                tracks.append(Track(number, title.strip(), "", "", views.strip()))
                index += 3
            elif mode.startswith("fandom") or mode == "f":
                parts = details[index].split("\t")
                if len(parts) < 2:
                    raise ValueError("expected tab-separated Fandom rows")
                tracks.append(Track(int(parts[0].strip()), parts[1].strip()))
                index += 1
            else:
                raise ValueError("Choose YouTube, Spotify, or Fandom.")
        except (ValueError, IndexError) as error:
            warnings.append(f"Skipped line {index + 1}: {error}")
            index += 1

    ratings: dict[int, float] = {}
    for line in ratings_text:
        match = re.match(r"^\s*(\d+)\s*-\s*(.*?)\s*$", line)
        if not match:
            continue
        number, value = int(match.group(1)), match.group(2).strip()
        if not value or value.upper() == "X":
            continue
        try:
            ratings[number] = float(value)
        except ValueError:
            warnings.append(f"Invalid rating for track {number}: {value}")

    removals = [word for word in words_to_remove if word]
    for track in tracks:
        title = track.title
        for word in removals:
            title = title.replace(word, "")
        title = re.sub(r"\s+", " ", title).strip()
        if strip_track_numbers:
            title = re.sub(r"^\s*\d+\s*[-.)]?\s*", "", title)
        track.title = title
        track.rating = ratings.get(track.number, 5.5)
        if any(char in title for char in (":", "|")):
            warnings.append(f"Track {track.number} contains a character that may need changing in a filename: {title}")
    return [track for track in tracks if (track.rating or 0) >= 7.0], warnings
