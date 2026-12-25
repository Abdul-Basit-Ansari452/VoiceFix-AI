import os

os.environ.update(DATABASE_URL="sqlite:///:memory:", OPENAI_API_KEY="")
