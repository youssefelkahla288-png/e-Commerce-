import unittest
from types import SimpleNamespace
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


class StreamlitOpenAIAvailabilityTests(unittest.TestCase):
    def test_local_mode_is_only_option_without_api_key(self):
        app = AppTest.from_file("streamlit_app.py", default_timeout=10)

        with patch(
            "app.config.settings",
            SimpleNamespace(openai_api_key=""),
        ):
            app.run()

        self.assertFalse(app.exception)
        radios = app.sidebar.radio
        self.assertEqual(len(radios), 1)
        self.assertEqual(radios[0].options, ["Local — sans IA"])
        warning_text = " ".join(warning.value for warning in app.sidebar.warning)
        self.assertIn("aucune clé OPENAI_API_KEY", warning_text)
        self.assertEqual(len(app.chat_input), 1)

    def test_openai_mode_is_available_with_api_key(self):
        app = AppTest.from_file("streamlit_app.py", default_timeout=10)

        with patch(
            "app.config.settings",
            SimpleNamespace(openai_api_key="test-key"),
        ):
            app.run()

        self.assertFalse(app.exception)
        radios = app.sidebar.radio
        self.assertEqual(len(radios), 1)
        self.assertEqual(
            radios[0].options,
            ["Local — sans IA", "OpenAI — clé API requise"],
        )
        self.assertEqual(len(app.chat_input), 1)


if __name__ == "__main__":
    unittest.main()
