# Crypto Video Summarizer

This web application allows users to get AI-powered summaries of crypto-related YouTube videos. It can process single videos by URL and also monitor subscribed YouTube channels for new content, automatically summarizing new videos as they are published.

## Features

-   **User Authentication:** Secure user registration and login.
-   **On-Demand Summaries:** Submit any YouTube video URL for an immediate summary and list of mentioned cryptocurrencies.
-   **Channel Subscriptions:** Subscribe to channels to have new videos automatically processed.
-   **Background Worker:** A separate process that periodically checks for new videos from subscribed channels.
-   **Notifications:** Get notified when a new video from a subscribed channel is ready.
-   **Video History:** View a history of all videos you have processed.
-   **Semantic Search:** Search across all processed video transcripts based on meaning, not just keywords.
-   **Time-Based Filtering:** View videos that have been processed in a specific time frame (e.g., last 24 hours).
-   **Historical Price Tracking:** See the price of each mentioned cryptocurrency on the day the video was published.

## Getting Started

Follow these instructions to run the application locally.

### Step 1: Set Up Environment Variables

This application requires API keys for OpenAI and the YouTube Data API. You need to set these as environment variables in your terminal.

```bash
export OPENAI_API_KEY="your_openai_api_key_here"
export YOUTUBE_API_KEY="your_google_cloud_api_key_for_youtube_here"
```

-   Replace `"your_openai_api_key_here"` with your key from [OpenAI](https://platform.openai.com/account/api-keys).
-   Replace `"your_google_cloud_api_key_for_youtube_here"` with your API key from the [Google Cloud Console](https://console.cloud.google.com/apis/credentials). The "YouTube Data API v3" must be enabled for this key.

### Step 2: Install Dependencies

In the project's root directory, install the required Python packages using pip:

```bash
pip install -r requirements.txt
```

### Step 3: Run the Web Application

To start the main Flask web server, run the following command. The first time you run it, it will create a `users.db` file for the application's database.

```bash
python3 run.py
```

The application will be accessible in your web browser at **http://localhost:5001**.

### Step 4: (Optional) Run the Background Worker

The background worker is a separate process that monitors subscribed channels for new videos. To run it:

1.  Open a **new, separate terminal window**.
2.  Set the environment variables from Step 1 again in this new terminal.
3.  Run the following command:

```bash
python3 worker.py
```

This will start the worker, which will run once immediately and then every hour. You can leave this terminal window open to keep the worker running.

## How to Test the Features

1.  **Register and Login:** Go to http://localhost:5001, click "Register" to create an account, and then log in.
2.  **Subscribe to a Channel:** After logging in, you will be on your dashboard. Add a YouTube channel URL (e.g., `https://www.youtube.com/c/GoogleDevelopers`) to your subscriptions.
3.  **Summarize a Video:** Navigate back to the homepage, paste a YouTube video URL into the form, and click "Summarize." You will be taken to a page showing the summary and any mentioned coins.
4.  **Check History & Notifications:** Use the navigation links to view your video history and check for any new notifications from the background worker.
5.  **Test Search & Filtering:** Go to the "Search" page to perform a semantic search, or the "Videos" page to filter recently processed videos by time.
6.  **Check Price History:** Navigate to the "Tokens" page to see a list of all mentioned coins. Click on any coin to see a history of its price at the time of each video mention.
