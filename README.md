# Detecting Cyberattacks on Automotive CAN Bus Using Deep Learning

Course project · **Deep Learning in Cybersecurity** · Astana IT University

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Bekzhan22/can-bus-intrusion-detection/blob/main/notebooks/CAN_IDS_Colab.ipynb)

An intrusion detection system (IDS) for the in-vehicle **CAN bus**. Deep learning models
(1D-CNN, Bi-LSTM, CNN-LSTM) look at short sequences of CAN messages and decide whether
the car's network is under attack, and which attack it is: **DoS, Fuzzy, Gear spoofing or RPM spoofing**.

---

## 1. Problem

A modern car has 50–100 electronic control units (ECUs): engine, brakes, steering,
airbags, dashboard. They talk to each other over the **Controller Area Network (CAN)**,
a bus designed in the 1980s for reliability, not security:

* **No authentication.** Any ECU can send any message; receivers cannot tell who sent it.
* **No encryption.** Everyone on the bus sees all traffic.
* **Broadcast + priority by ID.** The message with the lowest ID always wins the bus.

An attacker who gets access to the bus (through the OBD-II port, a hacked infotainment
unit, Bluetooth or a telematics module) can inject fake messages: change the speedometer,
the gear shown on the dashboard, or block important messages entirely. The well-known
2015 Jeep Cherokee remote hack showed this can be done remotely.

Because the protocol itself cannot easily be changed in millions of cars, a practical
defence is an **intrusion detection system** that watches the traffic and raises an alarm
when it looks abnormal. Normal CAN traffic is very regular (most messages are sent
periodically, every 10–100 ms), so it is a good fit for machine learning.

## 2. CAN bus basics

A CAN frame (classic CAN 2.0A) contains:

| Field | Size | Meaning |
|-------|------|---------|
| Arbitration ID | 11 bits | Type of message, also its priority (lower = higher priority) |
| DLC | 4 bits | Data length, 0–8 bytes |
| Data | 0–8 bytes | Payload (e.g. RPM value, gear position) |
| CRC, ACK, etc. | | Error checking only, not security |

There is no sender address, so a message from an attacker looks exactly like a message from the real ECU.

## 3. Attack types

| Attack | How it works | What it looks like in traffic |
|--------|-------------|-------------------------------|
| **DoS** (Denial of Service) | Floods the bus with the highest-priority ID `0x000` every 0.3 ms | Other ECUs cannot send; huge number of identical frames, tiny time gaps |
| **Fuzzy** | Injects random IDs with random data every 0.5 ms | Unknown IDs, random payloads, car behaves strangely |
| **Gear spoofing** | Injects fake gear-position messages (a real ID) every 1 ms | Known ID, but sent much more often than normal, with a fixed payload |
| **RPM spoofing** | Injects fake engine-RPM messages every 1 ms | Same as above for the RPM ID; the gauge shows a wrong value |

Spoofing is the hardest to catch with simple rules because the ID is legitimate:
the model has to notice the abnormal **frequency** and **content** of the messages.

## 4. Dataset

**HCRL Car-Hacking Dataset** (Hacking and Countermeasure Research Lab, Korea University):
real traffic recorded from a Hyundai YF Sonata through the OBD-II port, with labelled attacks.
About 17.6 million frames in 4 files (DoS, Fuzzy, Gear, RPM). Each frame is labelled
`R` (normal) or `T` (injected).

Download instructions and the file format are in [`data/README.md`](data/README.md).

For a quick test without downloading anything, [`src/synthetic.py`](src/synthetic.py)
generates small synthetic files in the same format.

## 5. Method

### Preprocessing ([`src/preprocess.py`](src/preprocess.py))

1. Each CAN frame → **22 features**:
   * 11 bits of the CAN ID
   * 8 payload bytes, scaled to [0, 1]
   * DLC / 8
   * time since the previous frame (log scale) – catches flooding (DoS, Fuzzy)
   * time since the previous frame **with the same ID** (log scale) – catches spoofing
2. The stream is cut into **windows of 32 consecutive frames** (stride 16).
3. Label of a window = attack type if it contains at least one injected frame, else `Normal`.
4. Classes are sub-sampled to keep the dataset balanced and small enough for Colab.

Result: a tensor `X` of shape `(windows, 32, 22)` and labels `y ∈ {Normal, DoS, Fuzzy, Gear, RPM}`.

### Models ([`src/models.py`](src/models.py))

| Model | Idea | Params |
|-------|------|-------:|
| **1D-CNN** | 3 convolution layers slide over time and learn local patterns (e.g. the same ID repeating every 0.3 ms), then global average pooling | ~80 K |
| **Bi-LSTM** | 2-layer bidirectional LSTM reads the message sequence and remembers order and timing | ~145 K |
| **CNN-LSTM** | CNN extracts local features, LSTM models the sequence on top | ~50 K |

### Training ([`src/train.py`](src/train.py))

* Split: 70% train / 15% validation / 15% test (stratified)
* Loss: cross-entropy; optimizer: Adam (lr = 1e-3), batch size 128, 10 epochs
* The model with the best validation accuracy is kept

### Evaluation metrics

* Accuracy, precision, recall, F1 (per class and macro average)
* Confusion matrix
* **False alarm rate** – share of normal windows flagged as attacks
* **Miss rate** – share of attack windows classified as normal

## 6. Project structure

```
can-bus-intrusion-detection/
├── README.md                 ← you are here
├── requirements.txt
├── data/
│   └── README.md             ← how to download the dataset
├── notebooks/
│   └── CAN_IDS_Colab.ipynb   ← full pipeline, runs in Google Colab
├── src/
│   ├── synthetic.py          ← synthetic CAN data generator (quick test)
│   ├── preprocess.py         ← CSV → feature windows (.npz)
│   ├── models.py             ← CNN, LSTM, CNN-LSTM
│   └── train.py              ← training + evaluation + plots
└── results/                  ← metrics, confusion matrices, training curves
```

## 7. How to run

### Google Colab (easiest)

Click the **Open in Colab** badge above and run all cells (`Runtime → Run all`).
By default it uses synthetic data; set `USE_REAL_DATA = True` after putting the HCRL files in `data/car-hacking/`.

### Locally

```bash
git clone https://github.com/Bekzhan22/can-bus-intrusion-detection.git
cd can-bus-intrusion-detection
pip install -r requirements.txt

# 1. data: real (see data/README.md) or synthetic
python src/synthetic.py --out data/synthetic
# 2. preprocess
python src/preprocess.py --data-dir data/synthetic --out data/processed.npz
#    (real data: --data-dir data/car-hacking)
# 3. train and evaluate
python src/train.py --model cnn --epochs 10
python src/train.py --model lstm --epochs 10
python src/train.py --model cnn_lstm --epochs 10
```

Results are written to `results/<model>/`.

## 8. Results

*To be filled in after training on the real HCRL dataset.*

| Model | Accuracy | Macro F1 | False alarm rate | Miss rate |
|-------|---------:|---------:|-----------------:|----------:|
| 1D-CNN | | | | |
| Bi-LSTM | | | | |
| CNN-LSTM | | | | |

On the synthetic data all three models reach ~99.9% accuracy, which only shows that the
pipeline works; the synthetic attacks are much simpler than real ones.

## 9. Limitations and future work

* The dataset comes from a single car model; other cars use different IDs and timings.
* Windows are split randomly, so neighbouring windows can appear in both train and test;
  a time-based split would give a stricter estimate.
* A real IDS must run in real time on low-power hardware; model size and latency matter.
* Future work: unsupervised models (autoencoders) that detect **unknown** attacks by
  learning only normal traffic; testing on newer datasets such as ROAD or can-train-and-test.

## 10. References

1. E. Seo, H. M. Song, H. K. Kim. *GIDS: GAN based Intrusion Detection System for In-Vehicle Network.* PST 2018. (HCRL Car-Hacking Dataset)
2. H. M. Song, J. Woo, H. K. Kim. *In-vehicle network intrusion detection using deep convolutional neural network.* Vehicular Communications, 2020.
3. C. Miller, C. Valasek. *Remote Exploitation of an Unaltered Passenger Vehicle.* Black Hat USA, 2015.
4. HCRL Car-Hacking Dataset: https://ocslab.hksecurity.net/Datasets/car-hacking-dataset
