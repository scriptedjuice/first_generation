"""Сравнение с моделью через OpenRouter"""
import os
from openai import AsyncOpenAI

api_client = AsyncOpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.environ["OPENROUTER_API_KEY"],
    timeout=120,
)
