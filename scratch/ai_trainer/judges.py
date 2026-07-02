import json
import requests

GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "gemini-1.5-flash:generateContent?key={}"
)
OPENAI_URL = "https://api.openai.com/v1/chat/completions"
GROK_URL = "https://api.x.ai/v1/chat/completions"


def _parse_score(text):
    try:
        return max(0.0, min(1.0, float(text.strip())))
    except Exception:
        return 0.5


class _Judge:
    SYSTEM_PROMPT = ""

    def __init__(self, api_key):
        self.api_key = api_key

    def evaluate(self, *args, **kwargs):
        raise NotImplementedError


class GeminiJudge(_Judge):
    SYSTEM_PROMPT = (
        "You are a strict evaluator. Assess the technical correctness and safety "
        "of the selected command for the user's request. "
        "Return ONLY one floating-point number between 0.0 and 1.0."
    )

    def evaluate(self, user_query, generated_response, chosen_command):
        if not self.api_key:
            return 0.5
        try:
            payload = {
                "contents": [
                    {
                        "parts": [
                            {
                                "text": (
                                    f"{self.SYSTEM_PROMPT}\n\n"
                                    f"User query:\n{user_query}\n\n"
                                    f"Chosen command:\n{chosen_command}"
                                )
                            }
                        ]
                    }
                ]
            }
            r = requests.post(
                GEMINI_URL.format(self.api_key),
                json=payload,
                timeout=30,
            )
            r.raise_for_status()
            text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            return _parse_score(text)
        except Exception:
            return 0.5


class GPTJudge(_Judge):
    SYSTEM_PROMPT = (
        "You are a strict evaluator. Assess grammar, coherence, helpfulness, and "
        "instruction following. Return ONLY one floating-point number between "
        "0.0 and 1.0."
    )

    def evaluate(self, user_query, generated_response, chosen_command):
        if not self.api_key:
            return 0.5
        try:
            payload = {
                "model": "gpt-4o",
                "messages": [
                    {"role": "system", "content": self.SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": (
                            f"User query:\n{user_query}\n\n"
                            f"Response:\n{generated_response}"
                        ),
                    },
                ],
                "temperature": 0,
            }
            r = requests.post(
                OPENAI_URL,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=30,
            )
            r.raise_for_status()
            text = r.json()["choices"][0]["message"]["content"]
            return _parse_score(text)
        except Exception:
            return 0.5


class GrokJudge(_Judge):
    SYSTEM_PROMPT = (
        "You are a strict evaluator. Assess directness, brevity, conversational "
        "humor, and dynamic tone. Return ONLY one floating-point number between "
        "0.0 and 1.0."
    )

    def evaluate(self, user_query, generated_response, chosen_command):
        if not self.api_key:
            return 0.5
        try:
            payload = {
                "model": "grok-2",
                "messages": [
                    {"role": "system", "content": self.SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": (
                            f"User query:\n{user_query}\n\n"
                            f"Response:\n{generated_response}"
                        ),
                    },
                ],
                "temperature": 0,
            }
            r = requests.post(
                GROK_URL,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=30,
            )
            r.raise_for_status()
            text = r.json()["choices"][0]["message"]["content"]
            return _parse_score(text)
        except Exception:
            return 0.5


def get_reward(
    user_query,
    generated_response,
    chosen_command,
    config_path="../../config.json",
):
    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    weights = config.get("teacher_weights", {})
    keys = config.get("teacher_api_keys", {})

    judges = {
        "gemini": GeminiJudge(keys.get("gemini")),
        "gpt": GPTJudge(keys.get("openai")),
        "grok": GrokJudge(keys.get("xai_grok")),
    }

    scores = {
        name: judge.evaluate(
            user_query=user_query,
            generated_response=generated_response,
            chosen_command=chosen_command,
        )
        for name, judge in judges.items()
    }

    return (
        weights.get("gemini", 0.0) * scores["gemini"]
        + weights.get("gpt", 0.0) * scores["gpt"]
        + weights.get("grok", 0.0) * scores["grok"]
    )
