import unittest
from unittest.mock import MagicMock, Mock, patch

from shell_agent.retrieval import retrieve


class RetrievalTests(unittest.TestCase):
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
