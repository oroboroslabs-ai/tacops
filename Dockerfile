FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

ENV COMMONS_HOST=0.0.0.0
ENV COMMONS_PORT=8898
EXPOSE 8898
CMD ["python", "server.py"]
