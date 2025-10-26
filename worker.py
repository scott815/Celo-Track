import os
import logging
import time
from datetime import datetime
from apscheduler.schedulers.blocking import BlockingScheduler
from googleapiclient.discovery import build
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))
from app.models import Subscription, Video, User, Notification, CoinMention
from app.services.youtube_service import get_transcript
from app.services.database_service import DatabaseService
from app.services.ai_service import AIService
from app.services.price_service import PriceService

# ... (setup remains the same) ...
# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# --- API and Service Setup ---
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if not YOUTUBE_API_KEY or not OPENAI_API_KEY:
    raise ValueError("YOUTUBE_API_KEY and OPENAI_API_KEY environment variables must be set.")

youtube = build('youtube', 'v3', developerKey=YOUTUBE_API_KEY)
db_service = DatabaseService()
ai_service = AIService()
price_service = PriceService()

# --- Database Setup ---
DATABASE_URL = "sqlite:///users.db"
engine = create_engine(DATABASE_URL)
Session = sessionmaker(bind=engine)


def process_video_for_channel(video_id, channel_id, session):
    """Processes a video and associates it with all subscribed users."""

    video = session.query(Video).filter_by(video_id=video_id).first()

    if not video:
        logger.info(f"Processing new video: {video_id}")
        video_url = f"https://www.youtube.com/watch?v={video_id}"

        transcript = get_transcript(video_url)
        if transcript.startswith("Error:"):
            logger.error(f"Could not get transcript for {video_id}: {transcript}")
            return

        db_service.add_transcript(video_id, transcript)
        summary_data = ai_service.summarize_transcript(transcript)
        if "error" in summary_data:
            logger.error(f"Could not get summary for {video_id}: {summary_data['error']}")
            return

        video_title = "Unknown Title"
        published_at = datetime.utcnow()
        try:
            video_response = youtube.videos().list(part='snippet', id=video_id).execute()
            snippet = video_response['items'][0]['snippet']
            video_title = snippet['title']
            published_at = datetime.fromisoformat(snippet['publishedAt'].replace('Z', '+00:00'))
        except Exception as e:
            logger.error(f"Could not fetch video details for {video_id}: {e}")

        video = Video(
            video_id=video_id,
            title=video_title,
            summary=summary_data['summary'],
            mentioned_coins=summary_data['mentioned_coins'],
            published_at=published_at
        )
        session.add(video)
        session.commit()

        # Fetch and store coin prices
        for coin in video.mentioned_coins:
            price = price_service.get_historical_price(coin, published_at)
            if price:
                mention = CoinMention(video_id=video.id, coin_name=coin, price_at_publication=price)
                session.add(mention)
        session.commit()
        logger.info(f"Successfully processed and saved video: {video_title}")

    subscribers = session.query(User).join(Subscription).filter(Subscription.channel_id == channel_id).all()

    for user in subscribers:
        if video not in user.videos:
            user.videos.append(video)

            notification = Notification(
                user_id=user.id,
                video_id=video.id,
                message=f"A new video from a subscribed channel has been summarized: '{video.title}'"
            )
            session.add(notification)

    session.commit()
    logger.info(f"Associated video {video_id} and created notifications for {len(subscribers)} users.")


def fetch_and_process_new_videos():
    """The main job executed by the scheduler."""
    session = Session()
    try:
        logger.info("Starting job: Fetching new videos for subscribed channels.")

        query = select(Subscription.channel_id).distinct()
        unique_channels = session.execute(query).fetchall()
        channel_ids = [channel[0] for channel in unique_channels]

        if not channel_ids:
            logger.info("No channels are subscribed to. Skipping...")
            return

        for channel_id in channel_ids:
            logger.info(f"Checking channel: {channel_id}")
            published_after = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
            try:
                request = youtube.search().list(part="snippet", channelId=channel_id, publishedAfter=published_after, type="video", order="date")
                response = request.execute()
                for item in response.get("items", []):
                    process_video_for_channel(item["id"]["videoId"], channel_id, session)
            except Exception as e:
                logger.error(f"Error fetching videos for channel {channel_id}: {e}")

            time.sleep(5)
        logger.info("Job finished.")
    finally:
        session.close()

if __name__ == "__main__":
    scheduler = BlockingScheduler(timezone="UTC")
    scheduler.add_job(fetch_and_process_new_videos, 'interval', hours=1)
    logger.info("Starting background worker...")
    fetch_and_process_new_videos()
    scheduler.start()
