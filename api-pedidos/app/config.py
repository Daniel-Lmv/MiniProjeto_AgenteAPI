import os

API_TOKEN = os.environ["API_TOKEN"]
RATE_LIMIT_PER_MINUTE = int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "mtp_whsec_7Qk2vX9nL4pR8sT1bZ6c")
