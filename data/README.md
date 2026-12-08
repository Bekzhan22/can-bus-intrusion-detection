# Data

## Option A: real data (HCRL Car-Hacking Dataset)

The project uses the **Car-Hacking Dataset** from the Hacking and Countermeasure
Research Lab (HCRL), Korea University. It was recorded from a real car
(Hyundai YF Sonata) through the OBD-II port while attack messages were injected.

1. Open the official page: https://ocslab.hksecurity.net/Datasets/car-hacking-dataset
2. Download the archive (about 1 GB unpacked).
3. Put these four files into `data/car-hacking/`:

```
data/car-hacking/
├── DoS_dataset.csv
├── Fuzzy_dataset.csv
├── gear_dataset.csv
└── RPM_dataset.csv
```

(`normal_run_data.txt` is not needed: every attack file already contains
plenty of normal frames between the attacks.)

| File | Frames | Injected frames | What the attack does |
|------|-------:|----------------:|----------------------|
| DoS_dataset.csv   | ~3.67 M | ~0.59 M | floods the bus with ID `0x000` every 0.3 ms |
| Fuzzy_dataset.csv | ~3.84 M | ~0.49 M | random IDs + random data every 0.5 ms |
| gear_dataset.csv  | ~4.44 M | ~0.60 M | spoofs the gear message every 1 ms |
| RPM_dataset.csv   | ~4.62 M | ~0.65 M | spoofs the engine RPM message every 1 ms |

### File format

One CAN frame per line:

```
Timestamp,CAN_ID,DLC,DATA0,...,DATA7,Flag
1478198376.389427,0316,8,05,21,68,09,21,21,00,6f,R
1478198376.389636,0000,8,00,00,00,00,00,00,00,00,T
```

* `Timestamp` – time in seconds
* `CAN_ID` – 11-bit message identifier in hex
* `DLC` – number of data bytes (0–8)
* `DATA` – payload bytes in hex
* `Flag` – `R` = regular (normal) frame, `T` = injected (attack) frame

Then run:

```bash
python src/preprocess.py --data-dir data/car-hacking --out data/processed.npz
```

## Option B: synthetic data (for a quick test)

No download needed. It creates small files in the same format:

```bash
python src/synthetic.py --out data/synthetic --seconds 60
python src/preprocess.py --data-dir data/synthetic --out data/processed.npz
```

Results on synthetic data are almost perfect because the attacks are simple.
Use it to check that the code works, and report results on the real dataset.

## Citation

If you use the real dataset, cite:

> E. Seo, H. M. Song, H. K. Kim, "GIDS: GAN based Intrusion Detection System for
> In-Vehicle Network", 16th Annual Conference on Privacy, Security and Trust (PST), 2018.
