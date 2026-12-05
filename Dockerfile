FROM python@sha256:7032841967d07aa3353905945dc186901c89b6b319c61425f4439f677a4a8a34
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app/src

RUN mkdir -p /app/data

COPY requirements-lock.txt .
RUN pip install --no-cache-dir -r requirements-lock.txt

COPY pyproject.toml README.md ./
COPY src/ ./src/
COPY datasets/ ./datasets/
COPY policies/ ./policies/

EXPOSE 8000

CMD ["uvicorn", "voxguard.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
