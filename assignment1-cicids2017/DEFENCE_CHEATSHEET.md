# Assignment 1 — шпаргалка для защиты (CIC-IDS2017)

Как пользоваться: все цифры уже вписаны из твоих запусков. На защите говори фразами из блоков **EN**. Русский текст — чтобы ты сам понимал.

---

## 1. Цифры, которые надо знать наизусть

| Что | Значение | Откуда |
|---|---|---|
| Строк после очистки/дедупликации | **2,199,002** | Part A |
| Признаков (features) | **59** | Part A |
| Train / Val / Test | **1.54M / 332k / 327k** (70/15/15) | Part A |
| Доля атак в Test | **14.18 %** (Train 15.72 %, Val 14.46 %) | Part B, раздел 1 |
| Классы только в Train | **DoS Slowhttptest, SQL Injection, Heartbleed** | Part A |
| Logistic Regression: Test F1 / PR-AUC / FPR | **0.5804 / 0.3626 / 15.7 %** | Part B, раздел 4 |
| Decision Tree: Test F1 / PR-AUC / FPR | **0.9945 / 0.9942 / 0.13 %** |
| Random Forest (лучшая): Test F1 / PR-AUC / FPR | **0.9950 / 0.9998 / 0.086 %** (242 ложных тревоги на 280,643 benign) | Part B |
| HistGradientBoosting: Test F1 / PR-AUC / FPR | **0.9939 / 0.9994 / 0.14 %** | Part B |
| MLP: Test F1 / PR-AUC / FPR | **0.9829 / 0.9971 / 0.23 %** (recall 0.980) | Part C, раздел 4 |
| MLP: параметров / эпох / время | **57,473 / 20 (лучшая 18) / 347 s** на 803k строк |
| Самые трудные классы | **Bot** (RF 86 %, MLP 43 %), **PortScan** (RF 95 %, MLP 65 %), **Infiltration** (5 строк в Test) |
| Топ признаки (RF) | Bwd Packet Length Std/Max/Mean, Packet Length Variance/Std, Avg Packet Size, Fwd IAT Max | Part C |
| Multi-seed MLP F1 (mean ± std) | **0.9555 ± 0.0029** (400k строк, ≤ 8 эпох) | Part D, раздел 2 |
| Multi-seed HGB F1 (mean ± std) | **0.9953 ± 0.0002**, PR-AUC 0.9999 | Part D, раздел 2 |
| Невиданные семьи атак, recall seen → unseen | **Bot 0.91 → 0.00, DoS 0.998 → 0.01, Brute-Force 0.99 → 0.01, PortScan 1.00 → 0.29, DDoS 1.00 → 0.58, Web 0.98 → 0.86** | Part D, 3d |
| Сдвиг классов (TVD) / дрейф признаков (median KS) | **train–test 0.020 / 0.022** (max 0.037, Bwd Packets/s) | Part D, 3a–3b |
| Ансамбль HGB+MLP | F1 **0.9922** | Part D, 4b |
| Recall при FPR 0.1% | **HGB 99.8 %**, MLP 86.7 % | Part D, 4e |

---

## 2. Рассказ за 2 минуты (выучи)

**EN:**
> "I used CIC-IDS2017, a network-flow dataset with benign traffic and 14 attack types. In Part A I cleaned the data — removed identifiers like IPs, ports and timestamps, duplicates, constant columns, and replaced infinities — and made a **leak-free split**: inside each capture day the flows are cut into contiguous blocks in time order, 70/15/15, with no random shuffling, and I proved there is zero overlap between splits. The scaler and imputer were fitted on Train only.
> In Part B I trained baselines for binary detection: a dummy model, logistic regression, a decision tree, random forest and histogram gradient boosting. The threshold was tuned on Validation and Test was used once. Tree models were the strongest: Random Forest reached F1 0.995 and PR-AUC 0.9998 with only 0.09 % false alarms, while logistic regression only got F1 0.58.
> In Part C I trained a PyTorch MLP with batch norm, dropout, a class-weighted loss and early stopping on validation PR-AUC. It reached F1 0.983 and PR-AUC 0.997: much better than the linear model, slightly below the tree ensembles.
> In Part D I checked robustness: over 5 seeds the standard deviation of F1 is only 0.0002 for gradient boosting and 0.003 for the MLP, so the results are stable. The class mix and benign features drift only a little, but when an attack family is removed from training, recall collapses, for example DoS from 99.8 % to 1 % and Bot from 91 % to 0 %. So supervised models detect known attacks well but generalise worse to unseen ones. Finally I analysed errors: most missed attacks are Bot and PortScan: few training examples, and their flows look like small, short benign flows."

---

## 3. Вероятные вопросы и ответы

### Данные и утечка (Part A)

**Q: Why didn't you use a random split? / Почему не случайное разбиение?**
RU: Соседние потоки одной атаки почти одинаковые. Если перемешать случайно, почти копии попадут и в train, и в test, и модель "списывает". Результат будет нереально хорошим.
EN: "Neighbouring flows of the same attack are almost identical. A random split puts near-copies in both train and test, so the score is inflated. A chronological, block-based split simulates real deployment: we train on the past and test on the future."

**Q: What is data leakage? Give examples from your work.**
EN: "Leakage is when the model sees information during training that it would not have in real life. Examples: IP addresses and timestamps identify the attack directly; fitting the scaler on the whole dataset uses test statistics; random splitting of correlated flows. I removed identifiers, fitted preprocessing on Train only, and split by time blocks."

**Q: Why RobustScaler?**
RU: В сетевых признаках огромные выбросы. RobustScaler использует медиану и IQR, поэтому выбросы его не ломают.
EN: "Network features are heavy-tailed with huge outliers. RobustScaler uses the median and interquartile range, so outliers don't dominate the scaling."

**Q: Why were there infinities / NaNs?**
EN: "Flow Bytes/s and Flow Packets/s divide by flow duration; when the duration is zero we get infinity or NaN. I replaced them with NaN and imputed the Train median."

**Q: Why binary and not multi-class?**
EN: "Three attack classes exist only in Train, and some are tiny, so per-class evaluation on Test is impossible for them. Binary benign-vs-attack is supported by every split. I still report recall per attack class."

### Метрики (Part B)

**Q: Why not accuracy?**
RU: 80% трафика нормальный. Модель, которая всегда говорит "нормально", получает 80% accuracy и не ловит ни одной атаки. Это показывает Dummy.
EN: "The data is imbalanced. The dummy majority model gets high accuracy but zero recall. So I use precision, recall, F1, PR-AUC and the false-positive rate."

**Q: Precision vs recall in an IDS?**
EN: "Recall = share of attacks we catch. Precision = share of alerts that are real attacks. Low precision means analysts drown in false alarms; low recall means missed attacks."

**Q: Why PR-AUC and not only ROC-AUC?**
EN: "With many benign flows, ROC-AUC looks high even with many false alarms, because FPR is divided by a huge number of negatives. PR-AUC focuses on the attack class, so it is more honest for imbalanced data."

**Q: How did you choose the threshold?**
EN: "On Validation, I picked the threshold that maximises F1, then applied it unchanged to Test. Test is used only once, so the result is not tuned on it."

**Q: How did you handle class imbalance?**
EN: "class_weight='balanced' for sklearn models and pos_weight in the BCE loss for the MLP, so mistakes on the rare class cost more. Plus threshold tuning."

**Q: Why are trees better than logistic regression? / Почему LR так плохо (F1 0.58)?**
RU: 1) Граница между атакой и нормой нелинейная. 2) Признаки с огромными выбросами: даже после RobustScaler бывают гигантские значения, у LR коэффициенты получаются почти нулевые, и она почти не использует признаки. Деревьям масштаб не важен, они режут по порогам.
EN: "Two reasons. First, attack patterns are non-linear, e.g. 'small packets AND short duration'; a linear model draws one straight boundary, trees combine conditions. Second, the features are extremely heavy-tailed: even after robust scaling some values are huge, so logistic regression ends up with tiny coefficients. Trees split on thresholds, so they don't care about scale. A log transform of the features would likely help logistic regression."

**Q: Your trees get 99.5 % F1. Isn't that suspicious? Is there leakage?**
RU: CIC-IDS2017 известен тем, что атаки в нём легко отделимы (лабораторный трафик, атаки генерировались инструментами). Мы убрали IP/порты/время, дубли и сделали разбиение по блокам времени без пересечений, так что это не утечка. Но реальная сеть сложнее, и Part D показывает падение на невиданных атаках.
EN: "CIC-IDS2017 is known to be easy: attacks were generated by tools in a lab, so their flow statistics are very distinctive. I removed identifiers and duplicates and split by time blocks with zero overlap, so it is not leakage from the split. But real networks are harder, and Part D shows the drop for unseen attack families."

**Q: Why is Bot / PortScan hard?**
EN: "Few training examples, only 704 Bot and 885 PortScan rows in Train, and their flows are short and small, like normal traffic. Random Forest still catches 86 % of Bot and 95 % of PortScan; the MLP only 43 % and 65 %."

**Q: Infiltration recall 60 % / 0 %, is that bad?**
EN: "There are only 5 Infiltration flows in Test and 25 in Train, so this number is not statistically meaningful: one flow changes it by 20 %."

**Q: Random Forest vs Gradient Boosting?**
RU: RF — много независимых деревьев, голосуют (bagging, уменьшает разброс). Boosting — деревья строятся по очереди, каждое исправляет ошибки предыдущих.
EN: "Random Forest averages many independent deep trees (bagging, reduces variance). Gradient boosting builds shallow trees sequentially, each one fixing the errors of the previous ones (reduces bias)."

**Q: Why did you subsample the training data?**
EN: "To keep training time a few minutes on a CPU laptop. The subsample is stratified by attack label and keeps all rows of rare classes, so no attack type is lost. Gradient boosting used the full Train set."

### MLP (Part C)

**Q: Describe your network.**
EN: "Input 59 features, hidden layers 256, 128, 64 with BatchNorm, ReLU and Dropout 0.2, one output logit. Loss is BCEWithLogits with pos_weight for imbalance, optimiser AdamW with learning rate 1e-3, batch size 4096, early stopping on validation PR-AUC with patience 3."

**Q: What does BatchNorm / Dropout do?**
EN: "BatchNorm normalises activations in each batch, which makes training faster and more stable. Dropout randomly switches off neurons during training, which reduces overfitting."

**Q: Why early stopping? How do you know it does not overfit?**
EN: "I stop when validation PR-AUC stops improving and restore the best epoch. Train and validation loss curves stay close, so there is no strong overfitting."

**Q: Why is the MLP not better than trees?**
EN: "This is tabular data with heterogeneous features; tree ensembles are known to be very strong on tabular data. Deep learning wins more on raw sequences — packets, payloads, time series — where it can learn features itself. An MLP is still useful: smooth probabilities, easy to retrain online, and a base for sequence models."

**Q: Why sigmoid not softmax?**
EN: "Binary task, one output: sigmoid gives P(attack). BCEWithLogitsLoss applies the sigmoid internally, which is numerically stable."

### Robustness (Part D)

**Q: Why multiple seeds?**
EN: "Results depend on random initialisation and data order. One run could be lucky. With 5 seeds I report mean ± standard deviation: HGB F1 0.9953 ± 0.0002, MLP 0.9555 ± 0.0029. The std is much smaller than the gap between models, so the ranking is reliable."

**Q: What is distribution shift? Did you find it?**
EN: "Shift means test data differs from training data. I measured three things: the class-mix shift with total-variation distance, 0.02 between train and test; feature drift with the KS test on benign traffic, median 0.022 and no feature above 0.1; and the validation-to-test drop, below 0.01 F1. So normal traffic is stable. The real shift is new attack types: three classes exist only in Train, and unseen families are mostly missed."

**Q: What is the leave-one-family-out experiment?**
RU: Убираем, например, все DoS из обучения и смотрим, поймает ли модель DoS в тесте. Это имитация zero-day атаки.
EN: "I remove one attack family from training and validation and test whether the model still flags it. It simulates a zero-day attack. Recall collapses: DoS from 99.8 % to 1 %, brute force from 99 % to 1 %, Bot from 91 % to 0 %, PortScan to 29 %, DDoS to 58 %. Only web attacks stay at 86 %. So a supervised IDS mostly recognises known attacks; for zero-days you need anomaly detection and retraining."

**Q: Which attacks are hardest and why?**
EN: "Bot and PortScan (and Infiltration, but it has only 5 test flows): very few training examples, and their flows look like normal web traffic — small and short. Large volumetric attacks like DDoS and DoS Hulk are easy."

**Q: What do false positives look like?**
EN: "False alarms are benign flows with long gaps between forward packets and PSH flags, unusual timing that resembles slow attacks. Missed attacks are the opposite: tiny, very short flows with no active period and very high packets per second, which look like normal short connections."

**Q: How would you deploy this / reduce false alarms?**
EN: "Choose the threshold by an alert budget. At 0.1 % false alarms gradient boosting still catches 99.8 % of attacks, at 0.01 % it catches 98.5 %. Averaging MLP and boosting gave F1 0.992. Also retrain regularly and add anomaly detection for unknown attacks."

**Q: Why is the MLP in Part D (F1 0.956) weaker than in Part C (0.983)? / Почему MLP в Part D хуже?**
RU: Чтобы 10 запусков уложились в несколько минут, в Part D каждая MLP учится на 400k строк (а не 803k) и максимум 8 эпох (а не 20). В Part C метрика ещё росла на 18-й эпохе, значит в Part D сеть просто недоучена. Сильнее всего это бьёт по редким классам: Bot пропущен почти весь (99.7 %), PortScan на 60 %. Деревья учат редкие классы быстро, поэтому HGB не пострадал.
EN: "It is a compute budget choice, not a different model. To fit ten runs in a few minutes, each MLP in Part D uses 400k rows instead of 803k and at most 8 epochs instead of 20. In Part C validation PR-AUC was still improving at epoch 18, so the Part D MLP is under-trained. The rare classes suffer first: it misses almost all Bot and 60 % of PortScan. The point of Part D is the spread across seeds, and that spread is small, 0.003."

**Q: Limitations?**
EN: "Lab dataset from 2017, synthetic traffic, known labelling issues in CIC-IDS2017, binary task only, rare classes with few samples, and no truly unseen days in Test because every day is split internally."

**Q: Did you use AI?**
EN: "Yes, as disclosed in each notebook, AI helped draft the code. I ran everything myself, checked the numbers and I can explain each step."

---

## 5. Rubric extras notebook (`Assignment1_Rubric_Extras.ipynb`) — что там и как объяснять

Цифры впиши после запуска: `___`.

| Что | Значение |
|---|---|
| Лучший C для LR (по Val PR-AUC) | `___` |
| Лучшие RF max_depth / min_samples_leaf | `___ / ___` |
| Лучшие HGB max_depth / learning_rate / min_samples_leaf | `___ / ___ / ___` |
| Inference ms / 1,000 flows: LR / RF / HGB / ResMLP | `___ / ___ / ___ / ___` |
| ResMLP параметров, лучшие lr / weight_decay | `___`, `___ / ___` |
| 3-seed PR-AUC (42, 1024, 2026): LR / HGB / ResMLP | `___ / ___ / ___` |
| Noise stress ΔF1: LR / HGB / ResMLP | `___ / ___ / ___` |
| Unseen DoS recall drop: LR / HGB / ResMLP | `___ / ___ / ___` |

**Q: How did you tune hyper-parameters?**
EN: "Small grids, scored by PR-AUC on the Validation set only: C for logistic regression; max_depth and min_samples_leaf for random forest; max_depth, learning_rate and min_samples_leaf for gradient boosting; lr and weight_decay for the MLP. The best setting was refitted and Test was evaluated once with the validation threshold."

**Q: How did you measure inference latency?**
EN: "Batch prediction on 100,000 Test flows, best of three runs, converted to milliseconds per 1,000 flows, all on the same laptop CPU. Linear is fastest, trees are next, the MLP and the random forest are the slowest, but all are well under a few milliseconds per thousand flows, so all are fast enough for real-time use."

**Q: What is your explicit architectural choice?**
RU: Residual-блоки (x + f(x)) + cosine annealing LR + LayerNorm + GELU.
EN: "Residual blocks: the skip connection gives gradients a direct path, so the network trains stably and each block only learns a correction. LayerNorm instead of BatchNorm, because it normalises each sample and does not depend on how many rare attacks are in a batch. Cosine annealing: the learning rate starts high and smoothly decays to zero, so the last epochs are stable without a hand-tuned schedule."

**Q: Why not threshold 0.5?**
EN: "Because the classes are imbalanced and the loss is re-weighted, the scores are not calibrated around 0.5. I swept thresholds on Validation and show F1, precision, recall and FPR. I lock the max-F1 threshold; I also show an alert-budget point with FPR at most 0.1 % on Validation, and the naive 0.5 for comparison."

**Q: What is your regime-shift stress test?**
EN: "Three slices with frozen models and thresholds: a high-rate slice above the 99th percentile of Flow Packets/s, Gaussian noise added to all features, and an unseen DoS scenario where DoS is removed from training. I compare how much F1 or recall each model loses."

**Q: Explain your three error cases.**
EN: "Case 1, a rare attack missed as benign: its ten nearest training neighbours are mostly benign, so it sits inside the benign region; with about 1,800 times more benign data there, any boundary that catches it creates many false alarms. Case 2, a benign burst flagged as attack: extreme rate and timing values put it next to DoS and scan flows in feature space, on the attack side of a tree split. Case 3, the MLP and the trees disagree: trees make axis-aligned, piecewise decisions and can isolate small rare-class islands; the MLP draws a smooth boundary and smooths over them, so disagreements concentrate in rare classes."

---

## 4. Если не знаешь ответа

EN: "That's a good question. I did not test that directly, but my expectation is ___, and I would check it by ___."
