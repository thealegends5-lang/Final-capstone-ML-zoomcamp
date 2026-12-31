# Network intrusion detection (UNSW-NB15)

## The idea
A network connection comes in with information about it (duration, protocol, bytes, packets and so on). The project answers two questions:

1. Is it an attack or a normal connection?
2. If it is an attack, what kind?

There are two models, one for each question: XGBoost for safe or attack, and LightGBM for the attack type.

```
connection -> model 1 -> Safe
                      -> Attack -> model 2 -> attack type, or "Unknown attack"
```

The second model only learns from attack rows. If its confidence is below 0.6, the answer is `Unknown attack`.

## Data
UNSW-NB15: https://huggingface.co/datasets/Mireu-Lab/UNSW-NB15/tree/main

Download `train.csv` and `test.csv` and put them in a folder called `data`.

## Problems and what I did about them

### The file names are swapped
On the source site the smaller file is called train. The code takes the bigger file (175,341 rows) for training and the smaller one (82,332 rows) for testing.

### Many repeated rows
Without the `id` column, 67,601 training rows are duplicates. I drop them from the training data. The test data stays as it is.

### Very skewed features
Some columns have a few huge values. Tree models only care about the order of values, so the scripts don't need a log transform. The notebook uses it only for Logistic Regression.

### Text columns
`proto`, `service` and `state` are turned into 0/1 columns. New data is lined up with the training columns.

### Too many false alarms
With the usual 0.5 cut-off, 26.2% of normal test connections were flagged. I pick the threshold on validation data instead (about 0.832), which brings it down to 8.5%.

### Rare attack types
Some, like Worms, have very few rows. The second model uses `class_weight="balanced"`.

## Models I compared
Each model was tuned in the notebook. The validation F1 is measured with 2% false alarms.

| Model | Validation F1 | Test accuracy | Test false alarms |
|---|---|---|---|
| XGBoost | 0.905 | 92.7% | 8.5% |
| LightGBM | 0.901 | 93.3% | 8.1% |
| Random Forest | 0.891 | 93.3% | 6.2% |
| Decision Tree | 0.851 | 93.4% | 5.1% |
| Logistic Regression | 0.815 | 89.4% | 5.7% |

I chose XGBoost because it was the best on validation. It is not the best on the test data, but choosing by test results would make those results less honest.

For the attack type, LightGBM had the best macro F1 (0.63), ahead of Decision Tree (0.59), Random Forest (0.53) and Logistic Regression (0.44).

## Results on the test data

| Measure | Value |
|---|---|
| Accuracy | 92.7% |
| Recall (attacks caught) | 93.7% |
| False alarm rate | 8.5% |
| Correct type, when a type is named | 84.5% |

## What is still weak
- XGBoost does better on the training data than on validation, so it overfits somewhat.
- False alarms are 2% on validation but 8.5% on test, because the test data is distributed differently.
- 11,488 connections were marked `Unknown attack`.
- Fuzzers are hard: only about 59% of them are detected.
- A new kind of attack can slip through. When Fuzzers were hidden from training, only about 20% were caught on validation (a LightGBM test in the notebook).
- `attack_score_percent` is a model score, not a real probability.

## How to run
You need Python 3 and the data in `data/`. Run everything from inside the project folder.

```
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python train.py
python evaluate.py
```

`train.py` saves `ids_models.joblib`. You have to run it before the other scripts and the API. `evaluate.py` prints the results and saves `confusion_matrix.png`.

To check a CSV file with the same columns as the data:
```
python predict.py my_file.csv
```
The result goes to `predictions.csv`.

## FastAPI
```
uvicorn api:app --reload
```
Open http://127.0.0.1:8000/docs to try it in the browser.

`POST /predict` takes a **list** of connections, even for one. Each one needs all 42 feature columns (`id`, `label` and `attack_cat` are not needed). The easiest way to test it is with a real row from the data. Keep the server running and use a second terminal:

```
python -c "import pandas as pd; pd.read_csv('data/test.csv').head(1).drop(columns=['id','label','attack_cat']).to_json('payload.json', orient='records')"

curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" -d @payload.json
```

The answer looks like this:
```
[{"result":"Attack","attack_type":"Shellcode","attack_score_percent":92.3}]
```
This first row is really `Normal`, so it is one of the false alarms.

## Docker
The data has to be in `data/` before building, because the model is trained during the build.

```
docker build -t ids-api:v1 .
docker run --rm -p 8000:8000 ids-api:v1
```

Then open http://127.0.0.1:8000/docs, or use the same `curl` command as above. Press Ctrl+C to stop. If you change the data or the settings, build again.

If you get "port is already allocated", something is already using port 8000. Check with `docker ps`, or run on another port with `-p 8001:8000`.

## Kubernetes (local cloud-deployment simulation)

I added this part to cover the Kubernetes deployment criterion. I use [kind](https://kind.sigs.k8s.io/), which runs a Kubernetes cluster inside Docker on my local machine. It is free: no cloud account or credit card is required.

**Note:** This is a local Kubernetes cluster, not a public cloud server, so it does not provide a public URL.

`k8s/deployment.yaml` runs 2 replicas of the API, and `k8s/service.yaml` provides a single service address for accessing them.

### 1. Install kind and kubectl (Linux x86_64)

Docker must be installed and running first.

**Install kind:**

The official kind download website (`kind.sigs.k8s.io`) was unreachable from my network. Therefore, I downloaded the same official `kind` release binary directly from the Kubernetes SIGs GitHub Releases repository.

```bash
curl -fL --retry 3 --max-time 180 \
-o kind https://github.com/kubernetes-sigs/kind/releases/download/v0.33.0/kind-linux-amd64

chmod +x kind
sudo mv kind /usr/local/bin/kind
```

Verify the installation:

```bash
kind version
```

Expected version:

```text
kind v0.33.0
```

**Install kubectl:**

```bash
curl -fLO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"

chmod +x kubectl
sudo mv kubectl /usr/local/bin/kubectl
```

Verify:

```bash
kubectl version --client
```

### 2. Create the cluster and load the Docker image

Run these commands from the project root directory (the directory containing the Dockerfile):

```bash
# Build the API image
docker build -t ids-api:v1 .

# Create a local Kubernetes cluster
kind create cluster --name ids

# Load the local Docker image into the cluster
kind load docker-image ids-api:v1 --name ids
```

The image is relatively large, so loading it may take some time.

### 3. Deploy the application

```bash
kubectl apply -f k8s/

kubectl rollout status deployment/ids-api

kubectl get pods,svc
```

Wait until both API pods show `1/1 Running`.

**Important:** This deployment runs locally using kind. It demonstrates container orchestration, multiple replicas, and Kubernetes Services, but it is not a public cloud deployment.
### 3. Deploy
```
kubectl apply -f k8s/
kubectl rollout status deployment/ids-api
kubectl get pods,svc
```
Wait until both pods show `1/1 Running`.

### 4. Test
In one terminal:
```
kubectl port-forward service/ids-api 8000:8000
```
In a second terminal, from the project folder (with the venv active):
```
python -c "import pandas as pd; pd.read_csv('data/test.csv').head(1).drop(columns=['id','label','attack_cat']).to_json('payload.json', orient='records')"

curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" -d @payload.json
```
If port 8000 is busy, stop the Docker container from the previous section.

### If something fails
```
kubectl describe pod -l app=ids-api
kubectl logs deployment/ids-api
```

### 5. Delete the cluster when you are done
```
kind delete cluster --name ids
```

## Files
- `nootbook.ipynb`: EDA, model comparison and tuning
- `config.py`: settings
- `data_utils.py`: reads and prepares the data
- `train.py`: trains and saves both models
- `evaluate.py`: test results
- `predict.py`: checks a CSV file
- `api.py`: the FastAPI service
- `Dockerfile`, `.dockerignore`: for Docker
- `k8s/`: Kubernetes deployment and service
- `requirements.txt`: libraries
