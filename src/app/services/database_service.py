import chromadb
from chromadb.utils import embedding_functions
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DatabaseService:
    def __init__(self, path: str = "./chroma_db"):
        """
        Initializes the DatabaseService.
        """
        try:
            self.client = chromadb.PersistentClient(path=path)
            self.embedding_function = embedding_functions.DefaultEmbeddingFunction()
            self.collection = self.client.get_or_create_collection(
                name="video_transcripts",
                embedding_function=self.embedding_function
            )
            logger.info("ChromaDB client initialized and collection 'video_transcripts' is ready.")
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB: {e}")
            raise

    def add_transcript(self, video_id: str, transcript: str):
        """
        Adds a video transcript to the ChromaDB collection.
        """
        try:
            if self.collection.get(ids=[video_id])['ids']:
                logger.warning(f"Transcript for video_id '{video_id}' already exists. Skipping.")
                return

            self.collection.add(
                documents=[transcript],
                ids=[video_id],
                metadatas=[{"source": "youtube"}]
            )
            logger.info(f"Successfully added transcript for video_id '{video_id}'.")
        except Exception as e:
            logger.error(f"Failed to add transcript for video_id '{video_id}': {e}")
            raise

    def search_transcripts(self, query: str, n_results: int = 5) -> list[str]:
        """
        Performs a semantic search on the video transcripts.

        Args:
            query: The search query.
            n_results: The maximum number of results to return.

        Returns:
            A list of video IDs that are most relevant to the query.
        """
        try:
            results = self.collection.query(
                query_texts=[query],
                n_results=n_results
            )
            return results['ids'][0] if results and results['ids'] else []
        except Exception as e:
            logger.error(f"Failed to perform search: {e}")
            return []
