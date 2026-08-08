import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

try:
    from backend.app.state.models import ProjectAnalysis
except ModuleNotFoundError:
    from app.state.models import ProjectAnalysis


load_dotenv()


MODEL_NAME = os.getenv(
    "AEGIS_AI_MODEL",
    "gemini-3.6-flash",
)


class GeminiClient:

    def __init__(self):

        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise RuntimeError(
                "GEMINI_API_KEY environment variable is missing"
            )

        self.client = genai.Client(
            api_key=api_key
        )

    def analyze_project(
        self,
        repository_summary: str,
    ) -> ProjectAnalysis:

        prompt = f"""
You are the project-classification component of AegisChain,
a software supply-chain security platform.

Analyze the repository metadata below.

Your job is ONLY to classify the project and identify useful
security-analysis metadata.

Do NOT invent dependencies.
Do NOT invent vulnerabilities.
Do NOT claim a function is vulnerable.
Do NOT generate patches.

Identify:

- project type
- primary programming language
- ecosystems
- likely application entry points
- build system
- test framework
- useful security-analysis observations

Only use evidence present in the repository metadata.

Repository metadata:

{repository_summary}
"""

        response = self.client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=ProjectAnalysis,
            ),
        )

        return ProjectAnalysis.model_validate_json(
            response.text
        )

