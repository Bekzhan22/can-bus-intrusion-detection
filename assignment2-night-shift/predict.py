"""Score new URLs or log sequences with the saved models.

Usage:  python predict.py input.csv output.csv
The input CSV has a column "url" or a column "events" (for example "E5 E22 E5 E11").
The output has the same rows plus "score" (0 to 1) and "alert" (0 or 1).
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.nn.utils.rnn import pack_padded_sequence

MODELS = Path(__file__).resolve().parent / "models"


class CharCNN(nn.Module):                      # the same class as in notebook 02
    def __init__(self, vocab_size):
        super().__init__()
        self.emb = nn.Embedding(vocab_size, 32, padding_idx=0)
        self.conv = nn.Conv1d(32, 128, kernel_size=5)
        self.drop = nn.Dropout(0.3)
        self.out = nn.Linear(128, 1)

    def forward(self, x):
        x = self.emb(x).transpose(1, 2)
        x = torch.relu(self.conv(x)).max(dim=2).values
        return self.out(self.drop(x)).squeeze(1)


class LogLSTM(nn.Module):                      # the same class as in notebook 04
    def __init__(self, vocab_size):
        super().__init__()
        self.emb = nn.Embedding(vocab_size, 16, padding_idx=0)
        self.lstm = nn.LSTM(16, 64, batch_first=True)
        self.out = nn.Linear(64, 1)

    def forward(self, x, lengths):
        packed = pack_padded_sequence(self.emb(x), lengths, batch_first=True, enforce_sorted=False)
        _, (h, _) = self.lstm(packed)
        return self.out(h[-1]).squeeze(1)


def load_model(model_class, path):
    saved = torch.load(path, weights_only=True)
    model = model_class(len(saved["vocab"]) + 2)      # +2 for padding (0) and unknown (1)
    model.load_state_dict(saved["state_dict"])
    model.eval()                                      # switch dropout off
    return model, saved["vocab"], saved["max_len"]


def load_url_model(path=MODELS / "cnn.pt"):
    return load_model(CharCNN, path)


def load_log_model(path=MODELS / "rnn.pt"):
    return load_model(LogLSTM, path)


def encode(items, vocab, max_len):
    """Turn strings (or lists of events) into numbers: 0 = padding, 1 = unknown."""
    X = np.zeros((len(items), max_len), dtype=np.int64)
    lengths = np.ones(len(items), dtype=np.int64)
    for row, item in enumerate(items):
        ids = [vocab.get(token, 1) for token in item[:max_len]]
        X[row, :len(ids)] = ids
        lengths[row] = max(len(ids), 1)
    return torch.from_numpy(X), torch.from_numpy(lengths)


def score_in_batches(model, inputs, batch_size=1024):
    scores = []
    with torch.no_grad():
        for i in range(0, len(inputs[0]), batch_size):
            logits = model(*[t[i:i + batch_size] for t in inputs])
            scores.append(torch.sigmoid(logits).numpy())
    return np.concatenate(scores) if scores else np.array([])


def score_urls(urls, model, vocab, max_len):
    X, _ = encode(urls, vocab, max_len)
    return score_in_batches(model, [X])


def score_events(texts, model, vocab, max_len):
    sequences = [re.findall(r"E\d+", text) for text in texts]
    X, lengths = encode(sequences, vocab, max_len)
    return score_in_batches(model, [X, lengths])


def main():
    if len(sys.argv) != 3:
        sys.exit("Usage: python predict.py input.csv output.csv")
    data = pd.read_csv(sys.argv[1], dtype=str, keep_default_na=False, encoding="utf-8-sig")

    if "url" in data.columns:
        scores = score_urls(data["url"].tolist(), *load_url_model())
        threshold = json.loads((MODELS / "thresholds_url.json").read_text())["cnn"]
        name = "CNN (URLs)"
    elif "events" in data.columns:
        scores = score_events(data["events"].tolist(), *load_log_model())
        threshold = json.loads((MODELS / "thresholds_log.json").read_text())["rnn"]
        name = "LSTM (logs)"
    else:
        sys.exit("The input file needs a column 'url' or a column 'events'.")

    data["score"] = scores
    data["alert"] = (scores >= threshold).astype(int)
    data.to_csv(sys.argv[2], index=False)
    print(f"{name}: {len(data)} rows, {data['alert'].sum()} alerts, threshold {threshold:.6f} -> {sys.argv[2]}")


if __name__ == "__main__":
    main()
