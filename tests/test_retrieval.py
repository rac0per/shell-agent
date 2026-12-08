import unittest
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

from shell_agent.retrieval import PlannerIndex, references, retrieve


class RetrievalTests(unittest.TestCase):
    def test_planner_returns_full_sections_and_ranks_the_pending_operation(self):
        index = PlannerIndex(references())
        objective = "Export a TCP listener report, then archive the logs."
        lexical = index.search(objective, "Windows", pending={"log_archive"}, category_hints=False)
        ranked = index.search(objective, "Windows", pending={"log_archive"}, completed={"listeners"})
        self.assertEqual(lexical[0]["category"], "listeners")
        self.assertEqual([note["category"] for note in ranked], ["log_archive", "listeners"])
        root = Path(__file__).resolve().parents[1]
        for note in ranked:
            guide = (root / note["source"]).read_text(encoding="utf-8")
            self.assertEqual(note["section"], guide[guide.index("## Planning reference"):].strip())

    def test_failed_rebuild_leaves_active_planner_index_available(self):
        notes = [note for note in references() if note.get("scope") == "planner"]
        index = PlannerIndex(notes)
        before = index.search("Archive logs", "Linux")
        replacement = {**notes[0], "title": "Replacement TCP guide"}
        with self.assertRaisesRegex(ValueError, "require a title"):
            index.rebuild([replacement, {**notes[1], "section": ""}])
        self.assertEqual(index.search("Archive logs", "Linux"), before)
        self.assertEqual(index.search("TCP listeners", "Linux")[0]["title"], notes[0]["title"])
        index.rebuild([replacement, notes[1]])
        self.assertEqual(index.search("TCP listeners", "Linux")[0]["title"], "Replacement TCP guide")

    def test_hybrid_uses_context_and_filters_platform(self):
        model = Mock()
        vectors = MagicMock()
        vectors.__matmul__.return_value = [0.4, 0.99, 0.4, 0.78, 0.99, 0.3]
        with patch("shell_agent.retrieval.semantic_index", return_value=(model, vectors)):
            notes = retrieve("Make it twelve", "Linux", hybrid=True,
                             previous_question="Show the largest files")
        model.encode.assert_called_once_with("Show the largest files\nMake it twelve",
                                             normalize_embeddings=True)
        self.assertEqual([note["title"] for note in notes],
                         ["Linux file sizes and find implementations"])
