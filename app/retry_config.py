import os
from pathlib import Path
import certifi
from dotenv import load_dotenv
from google.genai import types

# Fix macOS Python SSL certificate verification and load env
os.environ["SSL_CERT_FILE"] = certifi.where()
load_dotenv(Path(__file__).parent / ".env")

retry_config = types.HttpRetryOptions(
    attempts=5,            # Total tries (1 initial try + up to 4 retries)
    initial_delay=1,       # Wait 1 second before the first retry
    exp_base=2,            # Multiply wait time by 7 each retry (exponential backoff)
    http_status_codes=[429, 500, 503, 504],  # Only retry transient errors
)
