"""
Fase 4 CRISP-DM: Modelo Híbrido 2 — Red Neuronal Profunda Bimodal 2D-CNN + LSTM con Atención Temporal
implementada en PyTorch para Predicción Geoespacial y Climática de Inundaciones.

JUSTIFICACIÓN CIENTÍFICA Y ARQUITECTÓNICA (Sección 3 Fase 4 de PLAN.md):
Integra dos arquitecturas de aprendizaje profundo especializadas en dominios complementarios:
1. Rama Espacial (2D-CNN): Procesa parches locales 5x5 centrados en cada celda con 5 canales
   topográficos/hidrológicos (elevación, pendiente, TWI, distancia al río, escorrentía LULC)
   para extraer patrones espaciales de convergencia morfológica de vecindad.
2. Rama Temporal (LSTM + Mecanismo de Atención Temporal): Procesa la secuencia diaria de 15 días
   previos de precipitación diaria, lluvia acumulada móvil e índice de precipitación antecedente (API),
   capturando la memoria no lineal de saturación del suelo.
3. Cabeza de Fusión Multimodal: Concatena la representación espacial (h_spatial), la representación
   temporal ponderada por atención (h_temporal) y el vector completo de 21 características puntuales
   de la celda, estimando la probabilidad calibrada de inundación.
"""
from __future__ import annotations

from typing import Any, Dict, Optional, Tuple
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset

from app.config import settings


class SpatioTemporalCNNLSTMNet(nn.Module):
    """Red Bimodal 2D-CNN (Morfología Espacial) + LSTM con Atención (Dinámica Climática) + MLP de Fusión."""

    def __init__(
        self,
        spatial_channels: int = 5,
        temporal_features: int = 3,
        tabular_features: int = 21,
        cnn_dim: int = 24,
        lstm_hidden: int = 24,
        dropout: float = 0.22,
    ):
        super().__init__()
        # 1. Rama 2D-CNN para parches espaciales 5x5
        self.spatial_cnn = nn.Sequential(
            nn.Conv2d(spatial_channels, 16, kernel_size=3, padding=1),
            nn.BatchNorm2d(16),
            nn.GELU(),
            nn.Conv2d(16, cnn_dim, kernel_size=3, padding=1),
            nn.BatchNorm2d(cnn_dim),
            nn.GELU(),
            nn.AdaptiveAvgPool2d((1, 1)),
        )

        # 2. Rama LSTM + Atención Temporal para series de 15 días
        self.temporal_lstm = nn.LSTM(
            input_size=temporal_features,
            hidden_size=lstm_hidden,
            num_layers=1,
            batch_first=True,
        )
        self.temporal_attention = nn.Sequential(
            nn.Linear(lstm_hidden, 12),
            nn.Tanh(),
            nn.Linear(12, 1),
        )

        # 3. Cabeza de Fusión (CNN + LSTM + Características puntuales)
        fusion_in_dim = cnn_dim + lstm_hidden + tabular_features
        self.fusion_head = nn.Sequential(
            nn.Linear(fusion_in_dim, 48),
            nn.BatchNorm1d(48),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(48, 20),
            nn.GELU(),
            nn.Linear(20, 1),
        )

    def forward(
        self,
        x_spatial: torch.Tensor,
        x_temporal: torch.Tensor,
        x_tabular: torch.Tensor,
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        # Rama espacial: (B, C, 5, 5) -> (B, cnn_dim)
        h_spatial = self.spatial_cnn(x_spatial).squeeze(-1).squeeze(-1)

        # Rama temporal: (B, 15, 3) -> (B, 15, lstm_hidden)
        lstm_out, _ = self.temporal_lstm(x_temporal)
        # Pesos de atención sobre los 15 días previos
        attn_scores = self.temporal_attention(lstm_out)  # (B, 15, 1)
        attn_weights = torch.softmax(attn_scores, dim=1)
        h_temporal = torch.sum(lstm_out * attn_weights, dim=1)  # (B, lstm_hidden)

        # Fusión multimodal
        fused = torch.cat([h_spatial, h_temporal, x_tabular], dim=1)
        logits = self.fusion_head(fused).squeeze(-1)
        return logits, attn_weights.squeeze(-1)


class HybridCNNLSTMClassifier:
    """Envoltura compatible con el pipeline científico para entrenamiento, inferencia y persistencia en PyTorch."""

    def __init__(
        self,
        epochs: int = 38,
        batch_size: int = 48,
        learning_rate: float = 0.0045,
        weight_decay: float = 1e-3,
        dropout: float = 0.22,
        seed: int = settings.random_seed,
    ):
        self.epochs = epochs
        self.batch_size = batch_size
        self.learning_rate = learning_rate
        self.weight_decay = weight_decay
        self.dropout = dropout
        self.seed = seed
        self.model_: Optional[SpatioTemporalCNNLSTMNet] = None
        self.mean_temporal_attention_: Optional[List[float]] = None

    def fit(
        self,
        X_spatial: np.ndarray,
        X_temporal: np.ndarray,
        X_tabular: np.ndarray,
        y: np.ndarray,
    ) -> "HybridCNNLSTMClassifier":
        """Entrena la red 2D-CNN + LSTM con pérdida logística ponderada por clase y optimizador AdamW."""
        torch.manual_seed(self.seed)
        np.random.seed(self.seed)

        self.model_ = SpatioTemporalCNNLSTMNet(
            spatial_channels=X_spatial.shape[1],
            temporal_features=X_temporal.shape[2],
            tabular_features=X_tabular.shape[1],
            dropout=self.dropout,
        )

        pos_count = max(1.0, float(np.sum(y == 1)))
        neg_count = max(1.0, float(np.sum(y == 0)))
        pos_weight = torch.tensor([neg_count / pos_count], dtype=torch.float32)

        criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
        optimizer = torch.optim.AdamW(
            self.model_.parameters(),
            lr=self.learning_rate,
            weight_decay=self.weight_decay,
        )
        scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=self.epochs)

        dataset = TensorDataset(
            torch.tensor(X_spatial, dtype=torch.float32),
            torch.tensor(X_temporal, dtype=torch.float32),
            torch.tensor(X_tabular, dtype=torch.float32),
            torch.tensor(y, dtype=torch.float32),
        )
        loader = DataLoader(dataset, batch_size=self.batch_size, shuffle=True)

        self.model_.train()
        for _ in range(self.epochs):
            for bx_sp, bx_tm, bx_tb, by in loader:
                optimizer.zero_grad()
                logits, _ = self.model_(bx_sp, bx_tm, bx_tb)
                loss = criterion(logits, by)
                loss.backward()
                optimizer.step()
            scheduler.step()

        # Registrar perfil medio de atención temporal en los 15 días
        self.model_.eval()
        with torch.no_grad():
            _, attn = self.model_(
                torch.tensor(X_spatial, dtype=torch.float32),
                torch.tensor(X_temporal, dtype=torch.float32),
                torch.tensor(X_tabular, dtype=torch.float32),
            )
            self.mean_temporal_attention_ = np.round(attn.numpy().mean(axis=0), 4).tolist()

        return self

    def predict_proba(
        self,
        X_spatial: np.ndarray,
        X_temporal: np.ndarray,
        X_tabular: np.ndarray,
    ) -> np.ndarray:
        """Retorna matriz (N, 2) de probabilidades [1-p, p]."""
        if self.model_ is None:
            raise RuntimeError("El modelo híbrido CNN+LSTM no ha sido entrenado.")
        self.model_.eval()
        with torch.no_grad():
            logits, _ = self.model_(
                torch.tensor(X_spatial, dtype=torch.float32),
                torch.tensor(X_temporal, dtype=torch.float32),
                torch.tensor(X_tabular, dtype=torch.float32),
            )
            probs_pos = torch.sigmoid(logits).numpy()
        probs_pos = np.clip(probs_pos, 1e-5, 1.0 - 1e-5)
        return np.column_stack([1.0 - probs_pos, probs_pos])

    def predict(
        self,
        X_spatial: np.ndarray,
        X_temporal: np.ndarray,
        X_tabular: np.ndarray,
    ) -> np.ndarray:
        """Predicción binaria a umbral 0.50."""
        return (self.predict_proba(X_spatial, X_temporal, X_tabular)[:, 1] >= 0.50).astype(int)

