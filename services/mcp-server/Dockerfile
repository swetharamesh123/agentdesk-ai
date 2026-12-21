FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 MCP_TRANSPORT=streamable-http MCP_HOST=0.0.0.0
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY server.py .
COPY data ./data
RUN useradd -m appuser && chown -R appuser /app
USER appuser
EXPOSE 8001
CMD ["sh", "-c", "python server.py --transport streamable-http --host 0.0.0.0 --port ${PORT:-8001}"]
