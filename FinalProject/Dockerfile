FROM python:3.12-slim

# lightgbm needs this library, the slim image doesn't have it
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# copy requirements first, so docker doesn't reinstall everything
# every time I change the code
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# train while building, so the model is ready inside the image
# (the data folder must be there before you build)
RUN python train.py

EXPOSE 8000

# 0.0.0.0, otherwise you can't reach it from outside the container
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8000"]
