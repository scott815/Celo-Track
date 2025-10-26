from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
import bcrypt
import json
from datetime import datetime

# Initialize the database extension
db = SQLAlchemy()

# Association table for the many-to-many relationship between users and videos
user_videos = db.Table('user_videos',
    db.Column('user_id', db.Integer, db.ForeignKey('user.id'), primary_key=True),
    db.Column('video_id', db.Integer, db.ForeignKey('video.id'), primary_key=True)
)

class User(UserMixin, db.Model):
    __tablename__ = 'user'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    subscriptions = db.relationship('Subscription', backref='user', lazy=True, cascade="all, delete-orphan")
    videos = db.relationship('Video', secondary=user_videos, lazy='subquery',
                             backref=db.backref('users', lazy=True))
    notifications = db.relationship('Notification', backref='user', lazy=True, cascade="all, delete-orphan")


    def set_password(self, password):
        self.password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    def check_password(self, password):
        return bcrypt.checkpw(password.encode('utf-8'), self.password_hash.encode('utf-8'))

class Subscription(db.Model):
    __tablename__ = 'subscription'
    id = db.Column(db.Integer, primary_key=True)
    channel_id = db.Column(db.String(255), nullable=False)
    channel_name = db.Column(db.String(255), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

class Video(db.Model):
    __tablename__ = 'video'
    id = db.Column(db.Integer, primary_key=True)
    video_id = db.Column(db.String(255), unique=True, nullable=False)
    title = db.Column(db.String(255), nullable=True)
    summary = db.Column(db.Text, nullable=False)
    mentioned_coins_json = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    published_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow) # New field for publish date
    coin_mentions = db.relationship('CoinMention', backref='video', lazy=True, cascade="all, delete-orphan")

    @property
    def mentioned_coins(self):
        if self.mentioned_coins_json:
            return json.loads(self.mentioned_coins_json)
        return []

    @mentioned_coins.setter
    def mentioned_coins(self, coins_list):
        self.mentioned_coins_json = json.dumps(coins_list)

class CoinMention(db.Model):
    __tablename__ = 'coin_mention'
    id = db.Column(db.Integer, primary_key=True)
    video_id = db.Column(db.Integer, db.ForeignKey('video.id'), nullable=False)
    coin_name = db.Column(db.String(100), nullable=False)
    price_at_publication = db.Column(db.Float, nullable=True) # Storing the price

class Notification(db.Model):
    __tablename__ = 'notification'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    video_id = db.Column(db.Integer, db.ForeignKey('video.id'), nullable=False)
    message = db.Column(db.String(255), nullable=False)
    read = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    video = db.relationship('Video')


def init_app(app):
    """Initializes the database with the Flask app."""
    db.init_app(app)
    with app.app_context():
        db.create_all()
