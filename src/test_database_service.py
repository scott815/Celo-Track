import unittest
from unittest.mock import patch, MagicMock
from app.services.database_service import DatabaseService

class TestDatabaseService(unittest.TestCase):

    @patch('chromadb.PersistentClient')
    @patch('chromadb.utils.embedding_functions.DefaultEmbeddingFunction')
    def test_initialization(self, mock_embedding_fn, mock_client):
        """Tests that the service initializes the client and collection correctly."""
        # Arrange
        mock_collection = MagicMock()
        mock_client.return_value.get_or_create_collection.return_value = mock_collection

        # Act
        db_service = DatabaseService(path="/fake/path")

        # Assert
        mock_client.assert_called_with(path="/fake/path")
        mock_client.return_value.get_or_create_collection.assert_called_with(
            name="video_transcripts",
            embedding_function=mock_embedding_fn.return_value
        )
        self.assertEqual(db_service.collection, mock_collection)

    @patch('chromadb.PersistentClient')
    @patch('chromadb.utils.embedding_functions.DefaultEmbeddingFunction')
    def test_add_transcript_success(self, mock_embedding_fn, mock_client):
        """Tests adding a new transcript successfully."""
        # Arrange
        mock_collection = MagicMock()
        mock_collection.get.return_value = {'ids': []} # Simulate transcript does not exist
        mock_client.return_value.get_or_create_collection.return_value = mock_collection
        db_service = DatabaseService()
        video_id = "video1"
        transcript = "This is a transcript."

        # Act
        db_service.add_transcript(video_id, transcript)

        # Assert
        mock_collection.add.assert_called_with(
            documents=[transcript],
            ids=[video_id],
            metadatas=[{"source": "youtube"}]
        )

    @patch('chromadb.PersistentClient')
    @patch('chromadb.utils.embedding_functions.DefaultEmbeddingFunction')
    def test_add_transcript_skips_duplicates(self, mock_embedding_fn, mock_client):
        """Tests that the service does not add a transcript if it already exists."""
        # Arrange
        mock_collection = MagicMock()
        # Simulate that a transcript with this ID already exists
        mock_collection.get.return_value = {'ids': ['video1']}
        mock_client.return_value.get_or_create_collection.return_value = mock_collection
        db_service = DatabaseService()
        video_id = "video1"
        transcript = "This is a transcript."

        # Act
        db_service.add_transcript(video_id, transcript)

        # Assert
        mock_collection.add.assert_not_called()

if __name__ == '__main__':
    unittest.main()
