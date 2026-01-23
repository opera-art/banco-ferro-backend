# Banco de Ferro - Backend
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY app/ ./app/
COPY run.py .

# Environment
ENV HOST=0.0.0.0
ENV PORT=8080

EXPOSE 8080

# Run
CMD ["python", "run.py"]
