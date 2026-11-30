FROM python:3.12-slim
WORKDIR /app
RUN useradd --create-home --uid 10001 terminal && mkdir -p /app/data && chown -R terminal:terminal /app
COPY requirements-authority.txt requirements-streaming.txt /app/
RUN pip install --no-cache-dir -r /app/requirements-authority.txt -r /app/requirements-streaming.txt
COPY --chown=terminal:terminal config/ /app/config/
COPY --chown=terminal:terminal backend/ /app/backend/
COPY --chown=terminal:terminal dist/client/ /app/dist/client/
USER terminal
EXPOSE 8787
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8787/api/health',timeout=2)" || exit 1
CMD ["python", "-m", "backend.server", "--host", "0.0.0.0", "--port", "8787"]
