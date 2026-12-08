"""
Train and evaluate a deep learning intrusion detector on preprocessed CAN windows.

Usage:
    python src/train.py --data data/processed.npz --model cnn      --epochs 10
    python src/train.py --data data/processed.npz --model lstm     --epochs 10
    python src/train.py --data data/processed.npz --model cnn_lstm --epochs 10

Outputs (in results/<model>/):
    model.pt                 - trained weights
    metrics.json             - accuracy, precision, recall, F1 (per class + macro)
    classification_report.txt
    confusion_matrix.png
    training_curves.png
"""
import argparse
import json
import os
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn as nn
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix,
                             precision_recall_fscore_support)
from sklearn.model_selection import train_test_split
from torch.utils.data import DataLoader, TensorDataset

from models import build_model, count_params


def set_seed(seed):
    np.random.seed(seed)
    torch.manual_seed(seed)


def make_loaders(X, y, batch_size, seed):
    # 70% train / 15% validation / 15% test, stratified so every class is in every split
    X_tr, X_tmp, y_tr, y_tmp = train_test_split(X, y, test_size=0.3, stratify=y, random_state=seed)
    X_va, X_te, y_va, y_te = train_test_split(X_tmp, y_tmp, test_size=0.5, stratify=y_tmp,
                                              random_state=seed)

    def loader(Xa, ya, shuffle):
        ds = TensorDataset(torch.from_numpy(Xa), torch.from_numpy(ya).long())
        return DataLoader(ds, batch_size=batch_size, shuffle=shuffle)

    print(f"train={len(y_tr):,}  val={len(y_va):,}  test={len(y_te):,}")
    return loader(X_tr, y_tr, True), loader(X_va, y_va, False), loader(X_te, y_te, False)


def run_epoch(model, loader, loss_fn, device, optimizer=None):
    train = optimizer is not None
    model.train(train)
    total_loss, preds, targets = 0.0, [], []
    with torch.set_grad_enabled(train):
        for xb, yb in loader:
            xb, yb = xb.to(device), yb.to(device)
            logits = model(xb)
            loss = loss_fn(logits, yb)
            if train:
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()
            total_loss += loss.item() * len(yb)
            preds.append(logits.argmax(1).cpu())
            targets.append(yb.cpu())
    preds, targets = torch.cat(preds).numpy(), torch.cat(targets).numpy()
    return total_loss / len(targets), accuracy_score(targets, preds), preds, targets


def plot_curves(history, path):
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for key in ("train", "val"):
        ax[0].plot(history[f"{key}_loss"], label=key)
        ax[1].plot(history[f"{key}_acc"], label=key)
    ax[0].set_title("Loss"); ax[1].set_title("Accuracy")
    for a in ax:
        a.set_xlabel("epoch"); a.legend(); a.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(path, dpi=120); plt.close(fig)


def plot_confusion(cm, classes, path, title):
    cm_norm = cm / cm.sum(axis=1, keepdims=True).clip(min=1)
    fig, ax = plt.subplots(figsize=(6, 5))
    im = ax.imshow(cm_norm, cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(len(classes)), classes, rotation=45)
    ax.set_yticks(range(len(classes)), classes)
    for i in range(len(classes)):
        for j in range(len(classes)):
            ax.text(j, i, f"{cm[i, j]}", ha="center", va="center",
                    color="white" if cm_norm[i, j] > 0.5 else "black", fontsize=9)
    ax.set_xlabel("Predicted"); ax.set_ylabel("True"); ax.set_title(title)
    fig.colorbar(im, ax=ax, fraction=0.046)
    fig.tight_layout(); fig.savefig(path, dpi=120); plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/processed.npz")
    ap.add_argument("--model", default="cnn", choices=["cnn", "lstm", "cnn_lstm"])
    ap.add_argument("--epochs", type=int, default=10)
    ap.add_argument("--batch-size", type=int, default=128)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--out", default="results")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    set_seed(args.seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    data = np.load(args.data, allow_pickle=True)
    X, y, classes = data["X"], data["y"], [str(c) for c in data["classes"]]
    print(f"Loaded {args.data}: X={X.shape}  device={device}")

    train_dl, val_dl, test_dl = make_loaders(X, y, args.batch_size, args.seed)
    model = build_model(args.model, X.shape[2], len(classes)).to(device)
    print(f"Model {args.model}: {count_params(model):,} trainable parameters")

    loss_fn = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)
    out_dir = os.path.join(args.out, args.model)
    os.makedirs(out_dir, exist_ok=True)

    history = {k: [] for k in ("train_loss", "train_acc", "val_loss", "val_acc")}
    best_val, t0 = -1.0, time.time()
    for epoch in range(1, args.epochs + 1):
        tr_loss, tr_acc, _, _ = run_epoch(model, train_dl, loss_fn, device, optimizer)
        va_loss, va_acc, _, _ = run_epoch(model, val_dl, loss_fn, device)
        for k, v in zip(history, (tr_loss, tr_acc, va_loss, va_acc)):
            history[k].append(v)
        print(f"epoch {epoch:>2}/{args.epochs}  train loss {tr_loss:.4f} acc {tr_acc:.4f}  |  "
              f"val loss {va_loss:.4f} acc {va_acc:.4f}")
        if va_acc > best_val:                  # keep the best model on validation
            best_val = va_acc
            torch.save(model.state_dict(), os.path.join(out_dir, "model.pt"))
    train_time = time.time() - t0

    # ---- final evaluation on the held-out test set ----
    model.load_state_dict(torch.load(os.path.join(out_dir, "model.pt"), map_location=device))
    _, test_acc, preds, targets = run_epoch(model, test_dl, loss_fn, device)
    labels = list(range(len(classes)))
    report = classification_report(targets, preds, labels=labels, target_names=classes,
                                   digits=4, zero_division=0)
    p, r, f1, _ = precision_recall_fscore_support(targets, preds, labels=labels,
                                                  average="macro", zero_division=0)
    cm = confusion_matrix(targets, preds, labels=labels)
    # binary view: attack vs normal (what matters most for an IDS)
    false_alarm = float(((preds != 0) & (targets == 0)).sum() / max((targets == 0).sum(), 1))
    missed = float(((preds == 0) & (targets != 0)).sum() / max((targets != 0).sum(), 1))

    print("\nTest set results\n" + report)
    print(f"False alarm rate (normal flagged as attack): {false_alarm:.4%}")
    print(f"Miss rate (attack classified as normal):     {missed:.4%}")

    metrics = {"model": args.model, "params": count_params(model), "epochs": args.epochs,
               "train_time_sec": round(train_time, 1), "test_accuracy": test_acc,
               "macro_precision": p, "macro_recall": r, "macro_f1": f1,
               "false_alarm_rate": false_alarm, "miss_rate": missed,
               "confusion_matrix": cm.tolist(), "classes": classes}
    with open(os.path.join(out_dir, "metrics.json"), "w") as f:
        json.dump(metrics, f, indent=2)
    with open(os.path.join(out_dir, "classification_report.txt"), "w") as f:
        f.write(report)
    plot_curves(history, os.path.join(out_dir, "training_curves.png"))
    plot_confusion(cm, classes, os.path.join(out_dir, "confusion_matrix.png"),
                   f"{args.model.upper()} - test set")
    print(f"\nSaved results to {out_dir}/")


if __name__ == "__main__":
    main()
