# Assignment 1 — шпаргалка для защиты (CIC-IDS2017)

Как пользоваться: впиши цифры из своих ноутбуков в пропуски `___`. На защите говори фразами из блоков **EN**. Русский текст — чтобы ты сам понимал.

---

## 1. Цифры, которые надо знать наизусть

| Что | Значение | Откуда |
|---|---|---|
| Строк после очистки/дедупликации | **2,199,002** | Part A |
| Признаков (features) | **59** | Part A |
| Train / Val / Test | **1.54M / 332k / 327k** (70/15/15) | Part A |
| Доля атак в Test | `___ %` | Part B, раздел 1 |
| Классы только в Train | **DoS Slowhttptest, SQL Injection, Heartbleed** | Part A |
| Logistic Regression: Test F1 / PR-AUC | `___ / ___` | Part B, раздел 4 |
| Random Forest: Test F1 / PR-AUC | `___ / ___` | Part B |
| HistGradientBoosting: Test F1 / PR-AUC / FPR | `___ / ___ / ___` | Part B |
| MLP: Test F1 / PR-AUC / FPR | `___ / ___ / ___` | Part C, раздел 4 |
| MLP: параметров / эпох / время | `~57k / ___ / ___ s` | Part C |
| Multi-seed MLP F1 (mean ± std) | `___ ± ___` | Part D, раздел 2 |
| Multi-seed HGB F1 (mean ± std) | `___ ± ___` | Part D, раздел 2 |
| Худшая "невиданная" семья атак, recall seen → unseen | `___: ___ → ___` | Part D, 3d |
| Recall при FPR 0.1% | `___` | Part D, 4e |

---

## 2. Рассказ за 2 минуты (выучи)

**EN:**
> "I used CIC-IDS2017, a network-flow dataset with benign traffic and 14 attack types. In Part A I cleaned the data — removed identifiers like IPs, ports and timestamps, duplicates, constant columns, and replaced infinities — and made a **leak-free split**: inside each capture day the flows are cut into contiguous blocks in time order, 70/15/15, with no random shuffling, and I proved there is zero overlap between splits. The scaler and imputer were fitted on Train only.
> In Part B I trained baselines for binary detection: a dummy model, logistic regression, a decision tree, random forest and histogram gradient boosting. The threshold was tuned on Validation and Test was used once. Tree models were the strongest, with F1 about ___ and PR-AUC about ___.
> In Part C I trained a PyTorch MLP with batch norm, dropout, a class-weighted loss and early stopping on validation PR-AUC. It reached F1 ___, which is close to the tree models.
> In Part D I checked robustness: over 5 seeds the standard deviation is only ___, so the results are stable. I measured distribution shift and found that when an attack family is removed from training, recall drops from ___ to ___. So supervised models detect known attacks well but generalise worse to unseen ones. Finally I analysed errors: most missed attacks are ___ and they look like small, short benign flows."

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

**Q: Why are trees better than logistic regression?**
EN: "Attack patterns are non-linear: e.g. 'many tiny packets AND short duration'. Logistic regression draws one straight boundary; trees combine conditions and don't need scaling."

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
EN: "___ (e.g. Infiltration, Bot, web attacks): very few training examples, and their flows look like normal web traffic — small and short. Large volumetric attacks like DDoS and DoS Hulk are easy."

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
