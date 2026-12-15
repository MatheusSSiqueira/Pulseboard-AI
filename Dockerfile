FROM python:3.15-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY pulseboard ./pulseboard
RUN useradd -m app && chown -R app /app
USER app
EXPOSE 8000
CMD ["python", "-m", "pulseboard", "--host", "0.0.0.0", "--port", "8000"]
