FROM python:3.12-alpine
WORKDIR /app
COPY gate.py .
USER 65534:65534
ENTRYPOINT ["python", "/app/gate.py"]
