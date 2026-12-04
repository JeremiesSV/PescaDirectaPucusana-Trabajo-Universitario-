FROM python:3.12.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir pip==26.3 && pip install --no-cache-dir -r requirements.txt && useradd --system --uid 10001 pdp
COPY main.py .
COPY --from=mensajeria /topologia.py .
USER pdp
CMD ["python", "main.py"]
