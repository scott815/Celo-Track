import unittest
from unittest.mock import patch, MagicMock
from app.services.ai_service import AIService
import json
import os

class TestAIService(unittest.TestCase):
    def setUp(self):
        # Set a dummy key for tests
        os.environ['OPENAI_API_KEY'] = 'fake_key'

    # Patch the new OpenAI client path
    @patch('app.services.ai_service.OpenAI')
    def test_summarize_transcript_success(self, mock_openai_class):
        """Tests successful summarization and coin extraction with the new API client."""
        # Arrange
        mock_response_content = {
            "summary": "This is a summary.",
            "mentioned_coins": ["Bitcoin", "Ethereum"]
        }
        mock_response = MagicMock()
        mock_response.choices[0].message.content = json.dumps(mock_response_content)

        mock_client_instance = MagicMock()
        mock_client_instance.chat.completions.create.return_value = mock_response
        mock_openai_class.return_value = mock_client_instance

        ai_service = AIService()
        transcript = "A transcript about Bitcoin and Ethereum."

        # Act
        result = ai_service.summarize_transcript(transcript)

        # Assert
        self.assertEqual(result, mock_response_content)
        mock_client_instance.chat.completions.create.assert_called_once()

    def test_summarize_empty_transcript(self):
        """Tests that an empty transcript is handled correctly."""
        ai_service = AIService()
        transcript = "  "
        result = ai_service.summarize_transcript(transcript)
        self.assertEqual(result, {"error": "Transcript is empty."})

    @patch('app.services.ai_service.OpenAI')
    def test_summarize_api_error(self, mock_openai_class):
        """Tests the handling of an error from the OpenAI API."""
        mock_client_instance = MagicMock()
        mock_client_instance.chat.completions.create.side_effect = Exception("API connection error")
        mock_openai_class.return_value = mock_client_instance

        ai_service = AIService()
        transcript = "This is a valid transcript."
        result = ai_service.summarize_transcript(transcript)

        self.assertIn("error", result)
        self.assertIn("Failed to process transcript with AI", result["error"])

    def test_initialization_no_api_key(self):
        """Tests that the service raises an error if no API key is provided."""
        # Temporarily remove the key for this test
        original_key = os.environ.pop('OPENAI_API_KEY', None)
        with self.assertRaises(ValueError):
            AIService()
        # Restore the key
        if original_key:
            os.environ['OPENAI_API_KEY'] = original_key

if __name__ == '__main__':
    unittest.main()
