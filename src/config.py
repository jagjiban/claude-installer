# config.py
import os

# Replace this with your actual Claude API key or set it in the environment
API_KEY = os.getenv("ANTHROPIC_API_KEY", "your-api-key-here")

# Use the affordable Claude model
DEFAULT_MODEL = "claude-3-haiku-20240307"
