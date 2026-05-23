FROM python:3.11-slim

WORKDIR /app

COPY setup.py requirements.txt ./
RUN pip install --no-cache-dir -e .

COPY src/ src/
COPY config/ config/

EXPOSE 8000

CMD ["mimo-sentinel", "run", "--config", "config/config.yaml"]
