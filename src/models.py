"""
Deep learning models for CAN bus intrusion detection.

Input shape for all models: (batch, window, features)  e.g. (64, 32, 22)
Output: logits for each class (Normal, DoS, Fuzzy, Gear, RPM)

* CNN1D   - 1D convolutions slide over time and learn local patterns
            (e.g. "the same ID repeats every 0.3 ms" = DoS).
* LSTM    - a recurrent network that reads the frames one by one and
            remembers the sequence (order / timing of messages).
* CNNLSTM - CNN extracts local features, LSTM models the sequence on top.
"""
import torch
import torch.nn as nn


class CNN1D(nn.Module):
    def __init__(self, n_features, n_classes, channels=64, dropout=0.3):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv1d(n_features, channels, kernel_size=3, padding=1),
            nn.BatchNorm1d(channels), nn.ReLU(),
            nn.Conv1d(channels, channels * 2, kernel_size=3, padding=1),
            nn.BatchNorm1d(channels * 2), nn.ReLU(),
            nn.MaxPool1d(2),
            nn.Conv1d(channels * 2, channels * 2, kernel_size=3, padding=1),
            nn.BatchNorm1d(channels * 2), nn.ReLU(),
            nn.AdaptiveAvgPool1d(1),           # global average over time
        )
        self.head = nn.Sequential(nn.Flatten(), nn.Dropout(dropout),
                                  nn.Linear(channels * 2, n_classes))

    def forward(self, x):                      # x: (B, T, F)
        return self.head(self.net(x.transpose(1, 2)))   # Conv1d wants (B, F, T)


class LSTMNet(nn.Module):
    def __init__(self, n_features, n_classes, hidden=64, layers=2, dropout=0.3):
        super().__init__()
        self.lstm = nn.LSTM(n_features, hidden, num_layers=layers, batch_first=True,
                            dropout=dropout, bidirectional=True)
        self.head = nn.Sequential(nn.Dropout(dropout), nn.Linear(hidden * 2, n_classes))

    def forward(self, x):
        out, _ = self.lstm(x)                  # (B, T, 2H)
        return self.head(out.mean(dim=1))      # average over time


class CNNLSTM(nn.Module):
    def __init__(self, n_features, n_classes, channels=64, hidden=64, dropout=0.3):
        super().__init__()
        self.cnn = nn.Sequential(
            nn.Conv1d(n_features, channels, kernel_size=3, padding=1),
            nn.BatchNorm1d(channels), nn.ReLU(),
            nn.Conv1d(channels, channels, kernel_size=3, padding=1),
            nn.BatchNorm1d(channels), nn.ReLU(),
        )
        self.lstm = nn.LSTM(channels, hidden, batch_first=True)
        self.head = nn.Sequential(nn.Dropout(dropout), nn.Linear(hidden, n_classes))

    def forward(self, x):
        z = self.cnn(x.transpose(1, 2)).transpose(1, 2)   # back to (B, T, C)
        _, (h, _) = self.lstm(z)
        return self.head(h[-1])                # last hidden state


MODELS = {"cnn": CNN1D, "lstm": LSTMNet, "cnn_lstm": CNNLSTM}


def build_model(name, n_features, n_classes):
    if name not in MODELS:
        raise ValueError(f"unknown model '{name}', choose from {list(MODELS)}")
    return MODELS[name](n_features, n_classes)


def count_params(model):
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


if __name__ == "__main__":
    x = torch.randn(4, 32, 22)
    for name in MODELS:
        m = build_model(name, 22, 5)
        print(f"{name:<9} params={count_params(m):>8,}  out={tuple(m(x).shape)}")
