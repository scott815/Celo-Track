import unittest
import os
from unittest.mock import patch, MagicMock

os.environ['OPENAI_API_KEY'] = 'test_key_for_testing'
os.environ['YOUTUBE_API_KEY'] = 'test_youtube_key'


from flask import session
from app.app import app, db, User

class TestAuthEndpoints(unittest.TestCase):

    def setUp(self):
        app.config['TESTING'] = True
        app.config['SECRET_KEY'] = 'test-secret-key'
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.client = app.test_client()
        with app.app_context():
            db.drop_all()
            db.create_all()

    def tearDown(self):
        with app.app_context():
            db.session.remove()
            db.drop_all()

    def test_register_user_success(self):
        with self.client:
            response = self.client.post('/register', data={'username': 'testuser', 'password': 'password'}, follow_redirects=True)
            self.assertEqual(response.status_code, 200)
            self.assertIn(b'Registration successful! Please log in.', response.data)

    def test_register_user_duplicate(self):
        with self.client:
            self.client.post('/register', data={'username': 'testuser', 'password': 'password'})
            response = self.client.post('/register', data={'username': 'testuser', 'password': 'password'}, follow_redirects=True)
            self.assertIn(b'Username already exists', response.data)

    def test_login_and_logout_success(self):
        with self.client:
            self.client.post('/register', data={'username': 'testuser', 'password': 'password'})
            response = self.client.post('/login', data={'username': 'testuser', 'password': 'password'}, follow_redirects=True)
            self.assertEqual(response.status_code, 200)
            self.assertIn(b'Your Dashboard', response.data)

            logout_response = self.client.get('/logout', follow_redirects=True)
            self.assertEqual(logout_response.status_code, 200)
            self.assertIn(b'Summarize a YouTube Video', logout_response.data)

    @patch('app.app.youtube')
    @patch('app.app.ai_service')
    @patch('app.app.db_service')
    @patch('app.app.get_transcript')
    @patch('app.app._extract_video_id')
    def test_process_video_success_and_history(self, mock_extract_id, mock_get_transcript, mock_db_service, mock_ai_service, mock_youtube):
        with self.client:
            self.client.post('/register', data={'username': 'testuser', 'password': 'password'})
            self.client.post('/login', data={'username': 'testuser', 'password': 'password'})

            # Configure mocks
            mock_extract_id.return_value = "video123"
            mock_get_transcript.return_value = "A transcript."
            mock_ai_service.summarize_transcript.return_value = {"summary": "A summary.", "mentioned_coins": ["BTC"]}
            # Configure the youtube mock to return a definite string title
            mock_youtube.videos.return_value.list.return_value.execute.return_value = {
                'items': [{'snippet': {'title': 'A Great Video', 'publishedAt': '2023-01-01T00:00:00Z'}}]
            }

            # Test processing the video
            response = self.client.post('/', data={'video_url': 'https://www.youtube.com/watch?v=video123'})
            self.assertEqual(response.status_code, 200)
            self.assertIn(b"A Great Video", response.data)
            self.assertIn(b"A summary.", response.data)

            # Test that the video now appears in the history
            history_response = self.client.get('/history')
            self.assertIn(b"A Great Video", history_response.data)

if __name__ == '__main__':
    unittest.main()
