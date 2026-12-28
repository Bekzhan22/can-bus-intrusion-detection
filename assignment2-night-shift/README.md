# DLC Assignment 2: Operation Night Shift

Bekzhan Bulgankhan, CS-2404. A character-level CNN for phishing URLs and an LSTM for HDFS log anomalies.

## 1. Install
```
pip install -r requirements.txt
```

## 2. Put the datasets here (they are not included)
```
data/PhiUSIIL_Phishing_URL_Dataset.csv
data/HDFS_v1/preprocessed/Event_traces.csv
data/HDFS_v1/preprocessed/anomaly_label.csv
data/HDFS_v1/preprocessed/HDFS.log_templates.csv
```
- PhiUSIIL: https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset
- HDFS_v1: `HDFS_v1.zip` from Loghub, https://github.com/logpai/loghub. Our run used a Kaggle copy with the same folder (`ayenuryrr/loghub-hdfs-hadoop-distributed-file-system-data`), because Zenodo did not respond.

## 3. Run order
1. `01_urls_baseline.ipynb`: data check, split by domain, TF-IDF baseline
2. `02_char_cnn.ipynb`: CNN, threshold, test results
3. `03_redteam.ipynb`: scores `redteam_urls.csv`
4. `04_hdfs_rnn.ipynb`: count baseline, LSTM, order test
5. `05_handover.ipynb`: runs `predict.py`, forecast numbers

Models and thresholds are saved in `models/`, tables and figures in `outputs/`.

## 4. Score new data
```
python predict.py input.csv output.csv
```
`input.csv` needs a column `url` or a column `events` (for example `E5 E22 E5 E11`).
The output has two new columns: `score` (0 to 1) and `alert` (0 or 1).
