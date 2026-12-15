import unittest
from pathlib import Path
import tempfile

import review_helper_core as core


class DatabaseTests(unittest.TestCase):
    def sample(self):
        review = "A long review containing normal text and Japanese references. 日本語の漢字とかなを保持する。 " * 18
        rows = [
            {"Installment": "Season 1", "Score": "8.5/10", "Episodes": "2",
             "Ratings": "8.5, [8.0, 9.0]", "Arcs": "Arc A",
             "9+ Episodes": "[2]", "10/10 Episodes": "[]",
             "Music": "OST 1 : 約束は要らない — 菅野よう子",
             "Favourite Scenes": "s1e2 - 12:00 {A+}", "Review": review, "History": "No data available."},
            {"Installment": "Average", "Score": "8.5/10", "Episodes": "2",
             "Ratings": "8.5/10", "Arcs": "No information available.",
             "9+ Episodes": "1/2 (50%)", "10/10 Episodes": "0/2 (0%)",
             "Music": "Worth checking out.", "Favourite Scenes": "s1e2 - 12:00 {A+}",
             "Review": "=== Season 1 ===\nMain: 8.5 / 10\nCharacters: 9.0 / 10",
             "History": "Bingeability: High"},
        ]
        return review, rows

    def test_parse_render_multiline_database_and_unicode(self):
        review, rows = self.sample()
        table = core.render_review_table(rows, review_width=230)
        text = f"NAME: 風の谷のナウシカ\nRATING: 8.5/10\n{table}\n"
        parsed = core.parse_database_text(text)
        self.assertIn("風の谷のナウシカ", parsed)
        self.assertEqual(len(parsed["風の谷のナウシカ"]), 2)
        self.assertIn("菅野よう子", parsed["風の谷のナウシカ"][0]["Music"])
        self.assertIn("漢字とかな", parsed["風の谷のナウシカ"][0]["Review"])
        self.assertTrue(parsed["風の谷のナウシカ"][0]["Review"].startswith(review[:60]))

    def test_summary_and_score_search(self):
        _, rows = self.sample()
        database = {"Example": rows, "Other [DROPPED]": [dict(rows[1], Score="2.0/10")]}
        summary = core.library_summary(database)
        self.assertEqual(len(summary), 2)
        self.assertEqual(summary[0]["title"], "Example")
        self.assertEqual(core.find_shows_by_score(database, 8.5, 0.2)[0][0], "Example")

    def test_review_category_comparison(self):
        old = "=== Season 1 ===\nMain: 8.0 / 10\nCharacters: 9.0 / 10"
        new = "=== Season 1 ===\nMain: 8.5 / 10\nCharacters: 8.5 / 10"
        differences = core.compare_review_categories(old, new, 1.0)
        self.assertEqual(len(differences), 2)
        self.assertEqual(differences[0]["delta"], 0.5)

    def test_legacy_review_syntax_and_escaped_line_breaks(self):
        legacy = r"=== Season 1 ===\nMain - 5.0/10\nHumour: 7.5 / 10"
        parsed = core.parse_review_categories(legacy)
        self.assertEqual(parsed["Season 1"]["Main"], 5.0)
        self.assertEqual(parsed["Season 1"]["Humor"], 7.5)
        self.assertEqual(
            core.restore_escaped_newlines(r"first line\nsecond line"),
            "first line\nsecond line",
        )
        archive = {
            "Legacy title": [{
                "Installment": "Average",
                "Review": legacy,
                "Score": "6.0/10",
            }]
        }
        new_review = "=== Season 1 ===\nMain: 5.5 / 10\nHumor: 8.0 / 10"
        matches = core.find_similar_review_matches(archive, new_review, tolerance=1.0)
        self.assertEqual(len(matches), 2)

    def test_preliminary_aspects_table(self):
        text = "asps1: main++-, wb+\nasps2: char--"
        table = core.format_aspects_table(text, [0, 2], ["Season 1"])
        self.assertIn("Season 1 (episodes 1–2)", table)
        self.assertIn("asps1", table)
        self.assertIn("OVR", table)
        self.assertIn("2/1", table)

    def test_arc_formatter_includes_preliminary_average_and_mvp_counts(self):
        text = "mvp1: Alice. Bob.\nmvp2: Alice."
        arc = core.format_arc_section(
            "Opening Arc", 1, 2, 9.0, 8.25, "Alice", text, "A short review."
        )
        self.assertIn("9.00/10 (AVG: 8.25)", arc)
        self.assertIn("Official MVP of the arc: Alice", arc)
        self.assertIn("Alice: 2", arc)
        self.assertIn("A short review.", arc)

    def test_average_music_summary_and_composer_prompt_value(self):
        rows = [
            {"Installment": "Season 1", "Music": "Opening: Track A\nOST 1: Track B"},
            {"Installment": "Season 2", "Music": "Unworthy."},
        ]
        result = core.music_average(rows, 5, "Composer Name (OST1)")
        self.assertEqual(
            result,
            "2/5 worthy, or 40.00%.\nComposers: Composer Name (OST1)",
        )
        self.assertEqual(
            core.music_average([{"Music": "Unworthy."}]),
            "Unworthy.\nComposers: Irrelevant.",
        )
        self.assertEqual(
            core.music_average([{"Music": "", "Music Worthy": True}], 10, "Composer"),
            "0/10 worthy, or 0.00%.\nComposers: Composer",
        )

    def test_aspects_table_rows_are_structured_and_include_unmarked_episodes(self):
        rows = core.build_aspects_table_rows(
            "asps1: main++-, sp-, humor++\nasps3: char+",
            [0, 3], ["Season 1"],
        )
        self.assertEqual(rows[0][0], "section")
        self.assertEqual(rows[1][1][0], "asps1")
        self.assertEqual(rows[2][1][0], "asps2")
        self.assertTrue(all(len(values) == 1 + len(core.SHORT_CATEGORIES) for _, values in rows))
        self.assertEqual(rows[-1][1][0], "OVR")
        self.assertEqual(rows[-1][1][1], "2/1")
        self.assertEqual(rows[-1][1][2], "/1")

    def test_episode_tags_are_extracted_from_review_fields_in_episode_order(self):
        reviews = [
            "Episode notes\n{3}\nasps3: char+\nmvp3: Bob.\n",
            r"{1}\nasps1: main++-\nmvp1: Alice. Bob.\n{2}\nasps2: sp-\nmvp2: Cara.",
        ]
        result = core.extract_episode_tags_from_reviews(reviews)
        self.assertEqual(
            result,
            "asps1: main++-\nmvp1: Alice. Bob.\nasps2: sp-\nmvp2: Cara.\nasps3: char+\nmvp3: Bob.",
        )
        parsed, mvps = core.parse_episode_tags(result)
        self.assertEqual(parsed[1]["main"], (2, 1))
        self.assertEqual(parsed[2]["sp"], (0, 1))
        self.assertEqual(mvps["Bob"], 2)

    def test_favourite_scenes_can_be_saved_as_one_multi_season_list(self):
        text = "s1e1 - 21:22 {S+}, s1e4 - 12:10 {X}, s2e3 - 12:33 {A+}, s2e4 - 10:00 {X}"
        self.assertEqual(
            core.format_favourite_scenes_unified(text),
            "s1e1 - 21:22 {S+}, s1e4 - 12:10 {X}, s2e3 - 12:33 {A+}, s2e4 - 10:00 {X}",
        )

    def test_review_matching_includes_categories_from_multiple_seasons(self):
        old = (
            "=== Season 1 ===\nMain: 6.0 / 10\nCharacters: 7.0 / 10\n"
            "=== Season 2 ===\nMain: 8.0 / 10\nCharacters: 9.0 / 10"
        )
        new = (
            "=== Season 1 ===\nMain: 6.5 / 10\nCharacters: 7.5 / 10\n"
            "=== Season 2 ===\nMain: 8.5 / 10\nCharacters: 8.5 / 10"
        )
        parsed = core.parse_review_categories(new)
        self.assertEqual(set(parsed), {"Season 1", "Season 2"})
        archive = {
            "Two-season title": [{
                "Installment": "Average", "Review": old, "Score": "7.0/10",
            }]
        }
        matches = core.find_similar_review_matches(archive, new, tolerance=1.0)
        self.assertEqual(len(matches), 4)
        self.assertEqual({match["section"] for match in matches}, {"Season 1", "Season 2"})

    def test_episode_tags_and_template(self):
        data, mvps = core.parse_episode_tags("mvp1: Alice. Bob.\nasps1: main++-, wb+\nasps2: main-\n")
        self.assertEqual(data[1]["main"], (2, 1))
        self.assertEqual(mvps["Alice"], 1)
        template = core.review_template(3, 2)
        self.assertIn("mvp3:", template)
        self.assertIn("asps4:", template)
        self.assertLess(template.index("asps3:"), template.index("mvp3:"))

    def test_arc_mvp_summary(self):
        data = "mvp1: Alice. Bob.\nmvp2: Alice.\nmvp3: Cara.\n"
        self.assertEqual(core.arc_mvp_summary(data, 1, 2), [("Alice", 2), ("Bob", 1)])

    def test_repeated_asps_lines_accumulate_marks(self):
        data, _ = core.parse_episode_tags(
            "asps1: main++-, char+\nasps1: main-+, char--\n"
        )
        self.assertEqual(data[1]["main"], (3, 2))
        self.assertEqual(data[1]["char"], (1, 2))
        summaries = core.summarize_episode_tags_by_segments(
            "asps1: main++-\nasps1: main-+\n", [0, 1], ["Season 1"]
        )
        self.assertEqual(summaries[0]["categories"]["main"], [3, 2])

    def test_review_studio_calculation_action_is_wired(self):
        app_source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        self.assertIn('text="Create / Update Table"', app_source)
        self.assertIn("command=self._generate_studio", app_source)
        self.assertIn("def _studio_calculation(self):", app_source)

    def test_review_studio_restores_guided_workflows_and_separate_analysis(self):
        app_source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        self.assertIn('text="Live Analysis…"', app_source)
        self.assertIn('text="Build arc ratings…"', app_source)
        self.assertIn("def _open_arc_builder(self)", app_source)
        self.assertIn("def _open_overall_arc_summary(self)", app_source)
        self.assertIn("Preliminary Aspects Table", app_source)
        self.assertIn("Overall music details…", app_source)
        self.assertIn("live_analysis_tolerance = ttk.Spinbox", app_source)
        self.assertIn("def _update_average_music(self)", app_source)

    def test_review_studio_does_not_save_blank_widgets_over_previous_installment(self):
        app_source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        save_start = app_source.index("    def _save_studio_fields(")
        save_end = app_source.index("    def _sync_episode_tags_from_reviews(", save_start)
        save_method = app_source[save_start:save_end]
        self.assertIn("loaded_index = self._studio_loaded_row_index", save_method)
        self.assertIn("self.builder_rows[loaded_index]", save_method)
        self.assertNotIn("self.builder_rows[self.builder_selection]", save_method)
        self.assertIn("self._studio_loaded_row_index = None", app_source)

    def test_review_studio_shows_grid_and_reuses_review_episode_markers(self):
        app_source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        self.assertIn('aspect_columns = ("episode", *core.SHORT_CATEGORIES)', app_source)
        self.assertIn("core.build_aspects_table_rows(", app_source)
        self.assertIn("core.extract_episode_tags_from_reviews(reviews)", app_source)
        self.assertIn('text="Create / Update Table"', app_source)
        self.assertIn('text="Save Table…"', app_source)
        self.assertIn('text="Add to Database…"', app_source)
        self.assertIn('text="Open OST file renamer…"', app_source)

    def test_scene_formatter(self):
        full, grouped, overall = core.format_favourite_scenes(
            "Example", "s1e1 - 13:47 {X}, s1p1e2 - 10:00 {A+}, ova1e1 - 02:10 {B}"
        )
        self.assertNotIn("Episode 1 - 13:47", full)
        self.assertIn("Example I P1 - Episode 2", full)
        self.assertIn("Season 1 Part 1", grouped)
        self.assertIn("OVA 1", grouped)
        self.assertNotIn("e1 - 13:47", overall)
        self.assertIn("e2 - 10:00", overall)

    def test_table_builder(self):
        rows, metadata = core.build_review_rows([8, 10, 9, 7], [0, 2, 4], ["Season", "Season"], [8.5, 9.0])
        self.assertEqual(rows[0]["Installment"], "Season 1")
        self.assertEqual(rows[1]["Installment"], "Season 2")
        self.assertEqual(rows[-1]["Score"], "8.75/10")
        self.assertEqual(metadata["nine_plus"], 2)

    def test_music_parsing_keeps_kanji(self):
        raw = "1\n3:36\n約束は要らない\nYoko Kanno / 菅野よう子\n---\n1 - 8.5\n"
        tracks, warnings = core.parse_music_list(raw, "YouTube")
        self.assertEqual(len(tracks), 1)
        self.assertIn("菅野よう子", tracks[0].artist)
        self.assertIn("約束は要らない", tracks[0].title)
        self.assertEqual(warnings, [])

    def test_music_rename_preview_is_non_destructive(self):
        with tempfile.TemporaryDirectory() as directory:
            media = Path(directory)
            (media / "01.flac").write_bytes(b"audio")
            plan, _ = core.music_renames(media, "OST 1 : 約束は要らない - 8.5/10", "Solo Mission")
            self.assertEqual(len(plan), 1)
            self.assertEqual(plan[0].status, "Ready")
            self.assertTrue((media / "01.flac").exists())
            self.assertFalse(plan[0].destination.exists())

    def test_rename_collision_is_not_ready(self):
        with tempfile.TemporaryDirectory() as directory:
            media = Path(directory)
            (media / "01.mp3").write_bytes(b"source")
            destination = media / "[8.50] Track, #01.mp3"
            destination.write_bytes(b"existing")
            plan, _ = core.music_renames(media, "OST 1 : Track - 8.5/10", "Solo Mission")
            self.assertEqual(plan[0].status, "Skipped: destination exists")
            self.assertEqual(destination.read_bytes(), b"existing")

    def test_actual_anime_database_archive(self):
        archive = Path(__file__).resolve().parents[1] / "Anime.txt"
        database = core.load_database(archive)
        self.assertGreater(len(database), 0)
        self.assertIn("Vinland Saga", database)
        self.assertTrue(any(row.get("Installment") == "Average" for row in database["Vinland Saga"]))
        music_text = "\\n".join(row.get("Music", "") for row in database["Vinland Saga"])
        self.assertIsInstance(music_text, str)

    def test_legacy_archive_review_cells_produce_category_scores(self):
        archive = Path(__file__).resolve().parents[1] / "Anime.txt"
        database = core.load_database(archive)
        rows = database["Akashic Records of Bastard Magic Instructor"]
        average = next(row for row in rows if row.get("Installment") == "Average")
        parsed = core.parse_review_categories(average.get("Review", ""))
        self.assertIn("Season 1", parsed)
        self.assertEqual(parsed["Season 1"]["Main"], 4.75)
        self.assertIn("Story / Plot", parsed["Season 1"])

    def test_review_comparison_keeps_installment_parts_separate(self):
        old = "=== Season 1 Part 1 ===\nMain: 6.0 / 10\n=== Season 1 Part 2 ===\nMain: 8.0 / 10"
        new = "=== Season 1 Part 1 ===\nMain: 6.5 / 10\n=== Season 1 Part 2 ===\nMain: 7.5 / 10"
        parsed = core.parse_review_categories(old)
        self.assertEqual(parsed["Season 1 Part 1"]["Main"], 6.0)
        self.assertEqual(parsed["Season 1 Part 2"]["Main"], 8.0)
        differences = core.compare_review_categories(old, new, tolerance=1.0)
        self.assertEqual(len(differences), 2)

    def test_actual_listexample_music_file(self):
        example = Path(__file__).resolve().parents[1] / "listexample.txt"
        tracks, warnings = core.parse_music_list(example.read_text(encoding="utf-8-sig"), "YouTube")
        self.assertGreater(len(tracks), 0)
        self.assertTrue(any("菅野よう子" in track.artist for track in tracks))
        self.assertTrue(any("Dance of curse" in track.title for track in tracks))

    def test_flattened_category_review_is_parsed(self):
        text = "=== Season 1 === Main: 8.0 / 10 Characters: 9.0 / 10 === Season 2 === Story / Plot: 8.5 / 10"
        parsed = core.parse_review_categories(text)
        self.assertEqual(parsed["Season 1"]["Main"], 8.0)
        self.assertEqual(parsed["Season 1"]["Characters"], 9.0)
        self.assertEqual(parsed["Season 2"]["Story / Plot"], 8.5)

    def test_archive_search_finds_all_similar_review_matches(self):
        review = "=== Season 1 ===\nMain: 8.0 / 10\nCharacters: 9.0 / 10"
        rows = [
            {"Installment": "Average", "Review": review, "Score": "8.5/10"},
        ]
        database = {"One": rows, "Two": rows, "Three": rows}
        matches = core.find_similar_review_matches(database, review, tolerance=0.0)
        self.assertEqual(len(matches), 6)
        self.assertEqual({match["title"] for match in matches}, {"One", "Two", "Three"})

    def test_episode_tags_are_aggregated_by_season_boundaries(self):
        text = (
            "mvp1: Alice. Bob.\nasps1: main++-, wb+\n"
            "mvp2: Alice.\nasps2: char--\n"
            "mvp3: Bob.\nasps3: main+\n"
            "mvp4: Cara.\nasps4: vis-\n"
        )
        summaries = core.summarize_episode_tags_by_segments(
            text, [0, 2, 4], ["Season 1", "Season 2"]
        )
        self.assertEqual(summaries[0]["mvps"]["Alice"], 2)
        self.assertEqual(summaries[1]["mvps"]["Bob"], 1)
        self.assertEqual(summaries[0]["categories"]["main"], [2, 1])
        self.assertEqual(summaries[1]["categories"]["vis"], [0, 1])

    def test_real_archive_review_cells_keep_line_breaks(self):
        archive = Path(__file__).resolve().parents[1] / "Anime.txt"
        database = core.load_database(archive)
        review_values = [
            row.get("Review", "")
            for rows in database.values()
            for row in rows
            if row.get("Review", "").strip()
        ]
        self.assertGreater(len(review_values), 0)
        self.assertTrue(any("\\n" in review for review in review_values))


if __name__ == "__main__":
    unittest.main()
