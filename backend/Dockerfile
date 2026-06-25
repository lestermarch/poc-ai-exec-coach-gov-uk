# Backend (FastAPI) container for the Executive Coaching Agent.
# Keyless: authenticates to Foundry with the attached user-assigned managed identity.
FROM python:3.12-slim

WORKDIR /app

# Install the backend with Foundry + data + voice extras (azure-ai-projects, azure-cosmos,
# azure-identity, azure-ai-voicelive). uvicorn[standard] pulls websockets for the Voice Live bridge.
COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir ".[foundry,data,voice]" "uvicorn[standard]"

EXPOSE 8000

# api.app:app with src on the path.
CMD ["uvicorn", "api.app:app", "--app-dir", "src", "--host", "0.0.0.0", "--port", "8000"]
