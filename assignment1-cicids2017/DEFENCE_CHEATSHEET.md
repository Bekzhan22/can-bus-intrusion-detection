# Assignment 1 — шпаргалка для защиты (CIC-IDS2017)

Как пользоваться: впиши цифры из своих ноутбуков в пропуски `___`. На защите говори фразами из блоков **EN**. Русский текст — чтобы ты сам понимал.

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
| Multi-seed MLP F1 (mean ± std) | `___ ± ___` | Part D, раздел 2 |
| Multi-seed HGB F1 (mean ± std) | `___ ± ___` | Part D, раздел 2 |
| Худшая "невиданная" семья атак, recall seen → unseen | `___: ___ → ___` | Part D, 3d |
| Recall при FPR 0.1% | `___` | Part D, 4e |

---

## 2. Рассказ за 2 минуты (выучи)

**EN:**
> "I used CIC-IDS2017, a network-flow dataset with benign traffic and 14 attack types. In Part A I cleaned the data — removed identifiers like IPs, ports and timestamps, duplicates, constant columns, and replaced infinities — and made a **leak-free split**: inside each capture day the flows are cut into contiguous blocks in time order, 70/15/15, with no random shuffling, and I proved there is zero overlap between splits. The scaler and imputer were fitted on Train only.
> In Part B I trained baselines for binary detection: a dummy model, logistic regression, a decision tree, random forest and histogram gradient boosting. The threshold was tuned on Validation and Test was used once. Tree models were the strongest: Random Forest reached F1 0.995 and PR-AUC 0.9998 with only 0.09 % false alarms, while logistic regression only got F1 0.58.
> In Part C I trained a PyTorch MLP with batch norm, dropout, a class-weighted loss and early stopping on validation PR-AUC. It reached F1 0.983 and PR-AUC 0.997: much better than the linear model, slightly below the tree ensembles.
> In Part D I checked robustness: over 5 seeds the standard deviation is only ___, so the results are stable. I measured distribution shift and found that when an attack family is removed from training, recall drops from ___ to ___. So supervised models detect known attacks well but generalise worse to unseen ones. Finally I analysed errors: most missed attacks are Bot and PortScan: few training examples, and their flows look like small, short benign flows."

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
EN: "Results depend on random initialisation and data order. One run could be lucky. With 5 seeds I report mean ± standard deviation; the std is ___, so the model ranking is reliable."

**Q: What is distribution shift? Did you find it?**
EN: "Shift means test data differs from training data. I measured three things: class-mix shift with total-variation distance (___), feature drift with the KS test on benign traffic (median KS ___), and the drop from validation to test (___). And the strongest shift is new attack types."

**Q: What is the leave-one-family-out experiment?**
RU: Убираем, например, все DoS из обучения и смотрим, поймает ли модель DoS в тесте. Это имитация zero-day атаки.
EN: "I remove one attack family from training and validation and test whether the model still flags it. It simulates a zero-day attack. Recall dropped from ___ to ___ for ___, so a supervised IDS mostly recognises known attacks."

**Q: Which attacks are hardest and why?**
EN: "___ Bot and PortScan (and Infiltration, but it has only 5 test flows): very few training examples, and their flows look like normal web traffic — small and short. Large volumetric attacks like DDoS and DoS Hulk are easy."

**Q: What do false positives look like?**
EN: "Benign flows with unusual volume or timing, for example large transfers or long sessions, that resemble attack statistics."

**Q: How would you deploy this / reduce false alarms?**
EN: "Choose the threshold by an alert budget, e.g. FPR 0.1%: then recall is ___. Combine models (the average of MLP and boosting gave F1 ___), retrain regularly, and add anomaly detection for unknown attacks."

**Q: Limitations?**
EN: "Lab dataset from 2017, synthetic traffic, known labelling issues in CIC-IDS2017, binary task only, rare classes with few samples, and no truly unseen days in Test because every day is split internally."

**Q: Did you use AI?**
EN: "Yes, as disclosed in each notebook, AI helped draft the code. I ran everything myself, checked the numbers and I can explain each step."

---

## 4. Если не знаешь ответа

EN: "That's a good question. I did not test that directly, but my expectation is ___, and I would check it by ___."
