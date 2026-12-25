"""
CRNN (CNN + BiLSTM + CTC) neural architecture for handwritten word recognition.

Pipeline:
1. CNN Feature Extractor (5 convolutional blocks) -> height 64 -> 1, width W -> W//4.
2. Sequence Reshape -> `(T = W//4, Batch, Channels=512)`.
3. Bidirectional LSTM Stack (default 2 layers, hidden=256, bidirectional -> 512).
4. Linear Projection -> `(T, Batch, num_classes)` where class 0 = CTC `<BLANK>`.
5. Log-Softmax over class dimension for `torch.nn.CTCLoss(blank=0)`.
"""

from dataclasses import asdict, dataclass
import torch
import torch.nn as nn
import torch.nn.functional as F


@dataclass
class CRNNConfig:
    in_channels: int = 1
    img_height: int = 64
    num_classes: int = 80
    cnn_out_channels: int = 512
    lstm_hidden_size: int = 256
    lstm_num_layers: int = 2
    dropout: float = 0.25

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "CRNNConfig":
        valid_keys = {f for f in cls.__dataclass_fields__.keys()}
        return cls(**{k: v for k, v in data.items() if k in valid_keys})


class CRNN(nn.Module):
    """Modular CNN + BiLSTM + CTC model for variable-width word images."""

    WIDTH_DOWNSAMPLE_FACTOR = 4

    def __init__(self, config: CRNNConfig):
        super().__init__()
        self.config = config

        # CNN reduces H: 64 -> 32 -> 16 -> 8 -> 4 -> 1, and W: W -> W/2 -> W/4
        self.cnn = nn.Sequential(
            # Block 1: (1, 64, W) -> (64, 32, W/2)
            nn.Conv2d(config.in_channels, 64, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),
            # Block 2: (64, 32, W/2) -> (128, 16, W/4)
            nn.Conv2d(64, 128, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),
            # Block 3: (128, 16, W/4) -> (256, 8, W/4)
            nn.Conv2d(128, 256, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
            nn.Conv2d(256, 256, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=(2, 1), stride=(2, 1)),
            # Block 4: (256, 8, W/4) -> (512, 4, W/4)
            nn.Conv2d(256, 512, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(512),
            nn.ReLU(inplace=True),
            nn.Conv2d(512, 512, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(512),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=(2, 1), stride=(2, 1)),
            # Block 5: (512, 4, W/4) -> (cnn_out_channels, 1, W/4)
            nn.Conv2d(512, config.cnn_out_channels, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm2d(config.cnn_out_channels),
            nn.ReLU(inplace=True),
            nn.AdaptiveAvgPool2d((1, None)),
        )

        self.rnn = nn.LSTM(
            input_size=config.cnn_out_channels,
            hidden_size=config.lstm_hidden_size,
            num_layers=config.lstm_num_layers,
            bidirectional=True,
            dropout=config.dropout if config.lstm_num_layers > 1 else 0.0,
            batch_first=False,
        )

        self.dropout = nn.Dropout(p=config.dropout)
        self.classifier = nn.Linear(config.lstm_hidden_size * 2, config.num_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Forward pass.

        Args:
            x: Tensor shaped `(batch, 1, height=64, width)`

        Returns:
            log_probs shaped `(time_steps, batch, num_classes)` for CTCLoss
        """
        features = self.cnn(x)  # (B, C, 1, T)
        features = features.squeeze(2)  # (B, C, T)
        sequence = features.permute(2, 0, 1)  # (T, B, C)
        recurrent_out, _ = self.rnn(sequence)  # (T, B, 2*H)
        logits = self.classifier(self.dropout(recurrent_out))  # (T, B, num_classes)
        return F.log_softmax(logits, dim=-1)
