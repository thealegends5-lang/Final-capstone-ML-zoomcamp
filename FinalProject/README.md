# Network intrusion detection (UNSW-NB15)

This project looks at a network connection and answers two questions: is it an attack? And if it is, what kind?

I used two LightGBM models. The first one says Safe or Attack. The second one only runs on what the first one marked as an attack. If it is not sure about the type, it writes `Unknown attack`.

## Data
I used the UNSW-NB15 data from here:
https://huggingface.co/datasets/Mireu-Lab/UNSW-NB15/tree/main

Put `train.csv` and `test.csv` in a folder called `data`, next to the code files. The names are swapped on that site, so the code just takes the bigger file for training.

## How to run
Run these from inside the project folder:
```
pip install -r requirements.txt
python train.py
python evaluate.py
```

To check a new file (same columns as the data):
```
python predict.py my_file.csv
```
The result is saved in `predictions.csv`.

## API
After training, start the server:
```
uvicorn api:app --reload
```
Then open http://127.0.0.1:8000/docs to try it in the browser.

`POST /predict` takes a list of connections in JSON, with the same column names as the data. `id`, `label` and `attack_cat` are not needed. You get back `result`, `attack_type` and `attack_score_percent` for each one.

## Docker
Put the data in the `data` folder first, then:
```
docker build -t ids-api .
docker run --rm -p 8000:8000 ids-api
```
Open http://127.0.0.1:8000/docs. Press Ctrl+C to stop it. The model is trained during the build, so if the data or settings change, build again.

## Files
- `config.py`: the settings. Change things here.
- `data_utils.py`: reads and prepares the data.
- `train.py`: trains both models and saves them.
- `evaluate.py`: test results and the confusion matrix plot.
- `predict.py`: checks a new file.
- `api.py`: the FastAPI service.
- `Dockerfile`: runs the service in a container.

## Results
On the 82,332 test rows:

- Accuracy is 93.0%.
- It caught 92.2% of the attacks.
- 6.0% of the normal connections were flagged as attacks by mistake.
- When it named an attack type, it was right 87% of the time. It said `Unknown attack` 11,391 times.

## What I tried that did not work
I made the model bigger (1200 trees). F1 in cross-validation went up from 0.886 to 0.905, but on the test data accuracy dropped to 92.7% and false alarms went up to 8.8%. So I went back to the original settings.

## Watch out
- `attack_score_percent` is not a real probability. The cut-off is about 85, so you can see a connection with a score of 70 marked as Safe.
- I set false alarms to 2% on validation, but got 6% on test, because the test data is distributed differently.
