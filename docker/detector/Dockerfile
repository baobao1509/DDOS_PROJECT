# Match Python and artifact library versions from the training environment.
FROM python:3.14-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends nftables \
    && rm -rf /var/lib/apt/lists/*

# CPU inference only. The model was saved with TensorFlow 2.22.0rc0.
RUN pip install --no-cache-dir \
    --timeout 600 \
    --retries 10 \
    tensorflow-cpu==2.22.0rc0 \
    joblib==1.6.0 \
    numpy==2.5.3 \
    pandas==3.0.6 \
    scikit-learn==1.9.1

ENV PYTHONUNBUFFERED=1
WORKDIR /app

# The proxy stays the Compose service; start live_controller.py via compose exec.
CMD ["python", "proxy.py"]
