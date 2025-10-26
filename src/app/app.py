from flask import Flask, request, jsonify, render_template, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
import os
import re
from datetime import datetime, timedelta

from app.models import db, User, Subscription, Video, CoinMention, Notification, init_app as init_db
from app.services.youtube_service import get_transcript, _extract_video_id
from app.services.database_service import DatabaseService
from app.services.ai_service import AIService
from app.services.price_service import PriceService
import logging
from googleapiclient.discovery import build
from sqlalchemy import func


# ... (imports and setup remain the same) ...
# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# App Initialization
app = Flask(__name__)
app.config['SECRET_KEY'] = os.urandom(24)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize database
init_db(app)

# Initialize Login Manager
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# --- YouTube API Setup for video details ---
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")
if YOUTUBE_API_KEY:
    youtube = build('youtube', 'v3', developerKey=YOUTUBE_API_KEY)
else:
    logger.warning("YOUTUBE_API_KEY not set. Video titles will not be fetched.")
    youtube = None

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Initialize services
try:
    db_service = DatabaseService()
    ai_service = AIService()
    price_service = PriceService()
except Exception as e:
    logger.critical(f"Failed to initialize services: {e}")
    raise

# --- Helper Functions ---
def extract_channel_id(url: str) -> str | None:
    match = re.search(r'(?:youtube\.com\/(?:c\/|channel\/|@))([a-zA-Z0-9_-]+)', url)
    return match.group(1) if match else None

# --- Frontend Routes ---
@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        if not current_user.is_authenticated:
            flash("Please log in to process a video.")
            return redirect(url_for('login'))

        video_url = request.form.get('video_url')
        if not video_url:
            flash("Video URL is required.")
            return redirect(url_for('index'))

        video_id = _extract_video_id(video_url)
        if not video_id:
            flash("Invalid YouTube URL.")
            return redirect(url_for('index'))

        existing_video = Video.query.filter_by(video_id=video_id).first()
        if existing_video:
            if existing_video not in current_user.videos:
                current_user.videos.append(existing_video)
                db.session.commit()
            return render_template('result.html', summary=existing_video.summary, coins=existing_video.mentioned_coins, title=existing_video.title)

        transcript = get_transcript(video_url)
        if transcript.startswith("Error:"):
            flash(transcript)
            return redirect(url_for('index'))

        db_service.add_transcript(video_id, transcript)

        summary_data = ai_service.summarize_transcript(transcript)
        if "error" in summary_data:
            flash(summary_data['error'])
            return redirect(url_for('index'))

        video_title = "Unknown Title"
        published_at = datetime.utcnow()
        if youtube:
            try:
                video_response = youtube.videos().list(part='snippet', id=video_id).execute()
                snippet = video_response['items'][0]['snippet']
                video_title = snippet['title']
                published_at = datetime.fromisoformat(snippet['publishedAt'].replace('Z', '+00:00'))
            except Exception as e:
                logger.error(f"Could not fetch video details: {e}")

        new_video = Video(
            video_id=video_id,
            title=video_title,
            summary=summary_data['summary'],
            mentioned_coins=summary_data['mentioned_coins'],
            published_at=published_at
        )
        new_video.users.append(current_user)
        db.session.add(new_video)
        db.session.commit()

        for coin in new_video.mentioned_coins:
            price = price_service.get_historical_price(coin, published_at)
            if price:
                mention = CoinMention(video_id=new_video.id, coin_name=coin, price_at_publication=price)
                db.session.add(mention)
        db.session.commit()

        return render_template('result.html', summary=new_video.summary, coins=new_video.mentioned_coins, title=new_video.title)

    return render_template('index.html')

@app.route('/history')
@login_required
def history():
    videos = current_user.videos
    videos.sort(key=lambda v: v.created_at, reverse=True)
    return render_template('history.html', videos=videos)

@app.route('/video/<int:video_id>')
@login_required
def video_details(video_id):
    video = Video.query.get_or_404(video_id)
    if video not in current_user.videos:
        flash("You do not have permission to view this video.")
        return redirect(url_for('history'))
    return render_template('video_details.html', video=video)

@app.route('/search')
@login_required
def search():
    query = request.args.get('query', '')
    results = []
    if query:
        video_ids = db_service.search_transcripts(query)
        if video_ids:
            results = Video.query.filter(Video.video_id.in_(video_ids)).join(Video.users).filter(User.id == current_user.id).all()
    return render_template('search.html', results=results, query=query)

@app.route('/videos')
@login_required
def videos_by_time():
    hours = request.args.get('hours', 24, type=int)
    time_ago = datetime.utcnow() - timedelta(hours=hours)

    videos = Video.query.filter(Video.created_at >= time_ago).order_by(Video.created_at.desc()).all()

    return render_template('videos.html', videos=videos, hours=hours)

@app.route('/tokens')
@login_required
def tokens():
    # Query for distinct coin names
    coins = db.session.query(CoinMention.coin_name).distinct().order_by(CoinMention.coin_name).all()
    coin_names = [coin[0] for coin in coins]
    return render_template('tokens.html', coins=coin_names)

@app.route('/token/<string:coin_name>')
@login_required
def token_details(coin_name):
    mentions = CoinMention.query.filter(func.lower(CoinMention.coin_name) == func.lower(coin_name)).join(Video).order_by(Video.published_at.desc()).all()
    return render_template('token_details.html', mentions=mentions, coin_name=coin_name)

@app.route('/notifications')
@login_required
def notifications():
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).all()
    return render_template('notifications.html', notifications=notifications)

@app.route('/notifications/<int:notification_id>/read', methods=['POST'])
@login_required
def mark_notification_read(notification_id):
    notification = Notification.query.get_or_404(notification_id)
    if notification.user_id != current_user.id:
        return jsonify({"error": "Forbidden"}), 403
    notification.read = True
    db.session.commit()
    return redirect(url_for('notifications'))

# ... (other routes and API endpoints remain the same) ...
# ... (dashboard, login, register, logout) ...
@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            login_user(user)
            logger.info(f"User '{username}' logged in.")
            return redirect(url_for('dashboard'))

        flash('Invalid username or password.')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        if not username or not password:
            flash('Username and password are required.')
            return redirect(url_for('register'))

        if User.query.filter_by(username=username).first():
            flash('Username already exists.')
            return redirect(url_for('register'))

        new_user = User(username=username)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()

        logger.info(f"User '{username}' registered.")
        flash('Registration successful! Please log in.')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

# --- API Endpoints ---
# ... (API endpoints remain the same) ...
@app.route('/api/subscriptions', methods=['GET', 'POST'])
@login_required
def manage_subscriptions():
    if request.method == 'GET':
        subs = Subscription.query.filter_by(user_id=current_user.id).all()
        return jsonify([{"id": sub.id, "channel_id": sub.channel_id, "channel_name": sub.channel_name} for sub in subs])

    if request.method == 'POST':
        data = request.get_json()
        channel_url = data.get('channel_url')
        if not channel_url:
            return jsonify({"error": "channel_url is required."}), 400

        channel_id = extract_channel_id(channel_url)
        if not channel_id:
            return jsonify({"error": "Invalid YouTube channel URL."}), 400

        existing_sub = Subscription.query.filter_by(user_id=current_user.id, channel_id=channel_id).first()
        if existing_sub:
            return jsonify({"error": "Already subscribed."}), 400

        new_sub = Subscription(channel_id=channel_id, channel_name=channel_id, user_id=current_user.id)
        db.session.add(new_sub)
        db.session.commit()
        return jsonify({"message": "Subscribed successfully."}), 201

@app.route('/api/subscriptions/<int:sub_id>', methods=['DELETE'])
@login_required
def delete_subscription(sub_id):
    sub = Subscription.query.get_or_404(sub_id)
    if sub.user_id != current_user.id:
        return jsonify({"error": "Forbidden"}), 403
    db.session.delete(sub)
    db.session.commit()
    return jsonify({"message": "Unsubscribed successfully."}), 200

@app.route('/api/process-video', methods=['POST'])
@login_required
def process_video_api():
    data = request.get_json()
    video_url = data.get('video_url')
    if not video_url:
        return jsonify({"error": "Missing 'video_url'."}), 400

    transcript = get_transcript(video_url)
    if transcript.startswith("Error:"):
        return jsonify({"error": transcript}), 400

    video_id = _extract_video_id(video_url)
    db_service.add_transcript(video_id, transcript)

    summary_data = ai_service.summarize_transcript(transcript)
    if "error" in summary_data:
        return jsonify(summary_data), 500

    return jsonify(summary_data), 200
