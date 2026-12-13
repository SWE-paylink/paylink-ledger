FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MOCK_HOST=0.0.0.0

COPY mock_billers/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY mock_billers/ ./mock_billers/

EXPOSE 5001 5002 5003

# docker-compose overrides this command for each separate mock service.
CMD ["python", "mock_billers/electroco_mock.py"]
