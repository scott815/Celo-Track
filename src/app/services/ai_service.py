import os
from openai import OpenAI
import json
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AIService:
    def __init__(self, api_key: str = None):
        """
        Initializes the AIService.
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OpenAI API key not found. Please set the OPENAI_API_KEY environment variable.")
        self.client = OpenAI(api_key=self.api_key)
        logger.info("AIService initialized.")

    def summarize_transcript(self, transcript: str) -> dict:
        """
        Summarizes a transcript and extracts mentioned cryptocurrencies using the OpenAI API.
        """
        if not transcript.strip():
            return {"error": "Transcript is empty."}

        prompt = f"""
        Analyze the following video transcript. Provide a concise, high-level summary
        of the main topics discussed. Also, identify and list all cryptocurrencies
        mentioned by name or symbol (e.g., Bitcoin, BTC, Ethereum, ETH).

        Format your response as a single JSON object with two keys:
        1. "summary": A string containing the summary.
        2. "mentioned_coins": A list of strings, where each string is the name of a cryptocurrency.

        Transcript:
        ---
        {transcript}
        ---
        """

        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a helpful assistant skilled in summarizing content and identifying financial assets."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"}
            )

            content = response.choices[0].message.content
            result = json.loads(content)

            logger.info("Successfully summarized transcript and extracted coins.")
            return result
        except Exception as e:
            logger.error(f"An error occurred with the OpenAI API: {e}")
            return {"error": f"Failed to process transcript with AI. Details: {e}"}
