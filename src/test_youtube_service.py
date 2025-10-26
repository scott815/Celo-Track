import unittest
from unittest.mock import patch, MagicMock
from app.services.youtube_service import get_transcript
from youtube_transcript_api._errors import TranscriptsDisabled, NoTranscriptFound

class TestYoutubeService(unittest.TestCase):
    # Use a valid 11-character placeholder for the video ID
    VALID_VIDEO_ID = "12345678901"
    VALID_VIDEO_URL = f"https://www.youtube.com/watch?v={VALID_VIDEO_ID}"

    @patch('app.services.youtube_service.YouTubeTranscriptApi')
    def test_get_transcript_success(self, mock_api):
        # Arrange
        mock_transcript_list = MagicMock()
        mock_transcript = MagicMock()
        mock_transcript.fetch.return_value = [{'text': 'hello'}, {'text': 'world'}]
        mock_transcript_list.find_manually_created_transcript.return_value = mock_transcript
        mock_api.list_transcripts.return_value = mock_transcript_list

        # Act
        transcript = get_transcript(self.VALID_VIDEO_URL)

        # Assert
        self.assertEqual(transcript, "hello world")
        mock_api.list_transcripts.assert_called_with(self.VALID_VIDEO_ID)

    @patch('app.services.youtube_service.YouTubeTranscriptApi')
    def test_get_transcript_fallback_to_generated(self, mock_api):
        # Arrange
        mock_transcript_list = MagicMock()
        mock_generated_transcript = MagicMock()
        mock_generated_transcript.fetch.return_value = [{'text': 'auto'}, {'text': 'generated'}]
        # Correctly instantiate the exception with 3 arguments
        mock_transcript_list.find_manually_created_transcript.side_effect = NoTranscriptFound(
            self.VALID_VIDEO_ID, ['en'], {}
        )
        mock_transcript_list.find_generated_transcript.return_value = mock_generated_transcript
        mock_api.list_transcripts.return_value = mock_transcript_list

        # Act
        transcript = get_transcript(self.VALID_VIDEO_URL)

        # Assert
        self.assertEqual(transcript, "auto generated")

    @patch('app.services.youtube_service.YouTubeTranscriptApi')
    def test_transcripts_disabled(self, mock_api):
        # Arrange
        mock_api.list_transcripts.side_effect = TranscriptsDisabled(self.VALID_VIDEO_ID)

        # Act
        transcript = get_transcript(self.VALID_VIDEO_URL)

        # Assert
        self.assertEqual(transcript, "Error: Transcripts are disabled for this video.")

    @patch('app.services.youtube_service.YouTubeTranscriptApi')
    def test_no_transcript_found(self, mock_api):
        # Arrange
        # Correctly instantiate the exception with 3 arguments
        mock_api.list_transcripts.side_effect = NoTranscriptFound(
            self.VALID_VIDEO_ID, ['en'], {}
        )

        # Act
        transcript = get_transcript(self.VALID_VIDEO_URL)

        # Assert
        self.assertEqual(transcript, "Error: No transcript found for this video for any language.")

    def test_invalid_url(self):
        video_url = "this is not a valid youtube url"
        transcript = get_transcript(video_url)
        self.assertEqual(transcript, "Error: Invalid YouTube URL.")

if __name__ == '__main__':
    unittest.main()
