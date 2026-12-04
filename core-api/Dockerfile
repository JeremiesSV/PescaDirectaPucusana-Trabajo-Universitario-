FROM python:3.12.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 COVERAGE_FILE=/tmp/pdp.coverage PYTEST_ADDOPTS="-p no:cacheprovider"
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir pip==26.3 && pip install --no-cache-dir -r requirements.txt && useradd --system --uid 10001 pdp
COPY . .
USER pdp
CMD ["uvicorn", "app.main:iniciar", "--factory", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
