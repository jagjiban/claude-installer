import os
import time
from anthropic import Anthropic, HUMAN_PROMPT, AI_PROMPT

class ClaudeChat:
    def __init__(self):
        self.client = Anthropic()
        self.messages = []

    def add_user_message(self, message):
        self.messages.append(f"{HUMAN_PROMPT} {message}")

    def get_response(self):
        prompt = "\n".join(self.messages) + f"\n{AI_PROMPT}"
        response = self.client.completions.create(
            model="claude-3-haiku-20240307",
            prompt=prompt,
            max_tokens_to_sample=1000,
        )
        self.messages.append(f"{AI_PROMPT} {response.completion.strip()}")
        return response.completion.strip()