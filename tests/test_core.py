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

    def test_episode_tags_and_template(self):
        data, mvps = core.parse_episode_tags("mvp1: Alice. Bob.\nasps1: main++-, wb+\nasps2: main-\n")
        self.assertEqual(data[1]["main"], (2, 1))
        self.assertEqual(mvps["Alice"], 1)
        template = core.review_template(3, 2)
        self.assertIn("mvp3:", template)
        self.assertIn("asps4:", template)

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
        self.assertIn('text="Calculate & build review table"', app_source)
        self.assertIn("command=self._generate_studio", app_source)
        self.assertIn("def _studio_calculation(self):", app_source)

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
