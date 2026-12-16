FROM python:3.12-slim
WORKDIR /app
COPY . .
ENV PYTHONPATH=/app/src
EXPOSE 8765
CMD ["python", "-m", "job_agent.cli", "serve", "--port", "8765"]
