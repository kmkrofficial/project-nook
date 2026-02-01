FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install system dependencies if needed (e.g. gcc for some python packages)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Install python dependencies from pip
# We assume we are copying requirements.txt or using pip install with packages
# For this phase, since we don't have constraints file, we will list them or generate one
# Let's assume we create a requirements.txt first or install directly.
# Better to generate requirements.txt from venv in previous step? 
# Or just install the known packages for now for the initial setup.

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
