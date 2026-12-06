"""
Fase 4 CRISP-DM / Protocolo Científico SIPGI-IA (Secciones 5 y 8):
Modelo Híbrido 2 — Red Neuronal Profunda Bimodal 2D-CNN + LSTM con Atención Temporal Aditiva (Bahdanau)
implementada en PyTorch para Predicción Geoespacial y Climática de Inundaciones.

Soporta dos perfiles arquitectónicos auditados:
- `COMPACT_REGULARIZED` (P = 5,210 parámetros entrenables: CNN 5->12->16, LSTM 16, Attn 8, MLP 53->24->1),
  óptimo estadísticamente para muestras moderadas (N_train <= 1,500).
- `PAPER_ORIGINAL` (P = 11,850 parámetros entrenables: CNN 5->16->24, LSTM 24, Attn 12, MLP 69->48->20->1),
  preservado para reproducibilidad exacta del artículo científico.

Incorpora:
- Inicialización determinista diferenciada (Kaiming He en Conv2d/Linear, Xavier + Ortogonal en LSTM, forget_bias=+1.0).
- Monitoreo por época en conjunto de validación (D_val), Early Stopping (`patience`, `min_delta`, `min_epochs`),
  reducción adaptativa de learning rate (`ReduceLROnPlateau`), recorte de gradiente (`clip_grad_norm_`),
  gancho de poda `epoch_callback` para Optuna `HyperbandPruner`, registro completo de curvas de aprendizaje
  y restauración exacta de los mejores pesos (`copy.deepcopy(best_state_dict)`).
"""
from __future__ import annotations

import copy
from typing import Any, Callable, Dict, List, Optional, Tuple
import numpy as np
import torch
import torch.nn as nn
from sklearn.metrics import average_precision_score
from torch.utils.data import DataLoader, TensorDataset

from app.config import settings


ARCH_PROFILES: Dict[str, Dict[str, Any]] = {
    "COMPACT_REGULARIZED": {
        "cnn_mid": 12,
        "cnn_dim": 16,
        "lstm_hidden": 16,
        "attn_hidden": 8,
        "mlp_layers": [24],
    },
    "PAPER_ORIGINAL": {
        "cnn_mid": 16,
        "cnn_dim": 24,
        "lstm_hidden": 24,
        "attn_hidden": 12,
        "mlp_layers": [48, 20],
    },
}


class SpatioTemporalCNNLSTMNet(nn.Module):
    """Red Bimodal 2D-CNN (Morfología Espacial) + LSTM con Atención (Dinámica Climática) + MLP de Fusión."""

    def __init__(
        self,
        spatial_channels: int = 5,
        temporal_features: int = 3,
        tabular_features: int = 21,
        cnn_mid: int = 16,
        cnn_dim: int = 24,
        lstm_hidden: int = 24,
        attn_hidden: int = 12,
        mlp_layers: Optional[List[int]] = None,
        dropout: float = 0.22,
    ):
        super().__init__()
        mlp_dims = mlp_layers if mlp_layers is not None else [48, 20]

        # 1. Rama 2D-CNN para parches espaciales 5x5
        self.spatial_cnn = nn.Sequential(
            nn.Conv2d(spatial_channels, cnn_mid, kernel_size=3, padding=1),
            nn.BatchNorm2d(cnn_mid),
            nn.GELU(),
            nn.Conv2d(cnn_mid, cnn_dim, kernel_size=3, padding=1),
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
            nn.Linear(lstm_hidden, attn_hidden),
            nn.Tanh(),
            nn.Linear(attn_hidden, 1),
        )

        # 3. Cabeza de Fusión (CNN + LSTM + Características puntuales)
        fusion_in_dim = cnn_dim + lstm_hidden + tabular_features
        head_modules: List[nn.Module] = [
            nn.Linear(fusion_in_dim, mlp_dims[0]),
            nn.BatchNorm1d(mlp_dims[0]),
            nn.GELU(),
            nn.Dropout(dropout),
        ]
        prev_dim = mlp_dims[0]
        for next_dim in mlp_dims[1:]:
            head_modules.extend([nn.Linear(prev_dim, next_dim), nn.GELU()])
            prev_dim = next_dim
        head_modules.append(nn.Linear(prev_dim, 1))
        self.fusion_head = nn.Sequential(*head_modules)

        self._initialize_weights()

    def _initialize_weights(self) -> None:
        """Inicialización determinista diferenciada por arquitectura (Kaiming / Xavier / Ortogonal)."""
        for m in self.spatial_cnn.modules():
            if isinstance(m, nn.Conv2d):
                nn.init.kaiming_normal_(m.weight, nonlinearity="relu")
                if m.bias is not None:
                    nn.init.zeros_(m.bias)

        for name, param in self.temporal_lstm.named_parameters():
            if "weight_ih" in name:
                nn.init.xavier_uniform_(param.data)
            elif "weight_hh" in name:
                nn.init.orthogonal_(param.data)
            elif "bias" in name:
                nn.init.zeros_(param.data)
                # Sesgo de compuerta de olvido = +1.0 para preservar memoria hidrológica en los 15 días
                hidden_sz = param.shape[0] // 4
                param.data[hidden_sz : 2 * hidden_sz].fill_(1.0)

        for m in self.fusion_head.modules():
            if isinstance(m, nn.Linear):
                nn.init.kaiming_normal_(m.weight, nonlinearity="relu")
                if m.bias is not None:
                    nn.init.zeros_(m.bias)

    def forward(
        self,
        x_spatial: torch.Tensor,
        x_temporal: torch.Tensor,
        x_tabular: torch.Tensor,
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        h_spatial = self.spatial_cnn(x_spatial).squeeze(-1).squeeze(-1)
        lstm_out, _ = self.temporal_lstm(x_temporal)
        attn_scores = self.temporal_attention(lstm_out)
        attn_weights = torch.softmax(attn_scores, dim=1)
        h_temporal = torch.sum(lstm_out * attn_weights, dim=1)

        fused = torch.cat([h_spatial, h_temporal, x_tabular], dim=1)
        logits = self.fusion_head(fused).squeeze(-1)
        return logits, attn_weights.squeeze(-1)


class HybridCNNLSTMClassifier:
    """Envoltura compatible con el pipeline científico para entrenamiento con Early Stopping, inferencia y persistencia."""

    def __init__(
        self,
        epochs: int = 38,
        batch_size: int = 48,
        learning_rate: float = 0.0045,
        weight_decay: float = 1e-3,
        dropout: float = 0.22,
        arch_profile: str = "PAPER_ORIGINAL",
        pos_weight_mult: float = 1.0,
        max_grad_norm: float = 1.0,
        patience: int = 12,
        min_delta: float = 5e-4,
        min_epochs: int = 12,
        seed: int = settings.random_seed,
    ):
        self.epochs = int(epochs)
        self.batch_size = int(batch_size)
        self.learning_rate = float(learning_rate)
        self.weight_decay = float(weight_decay)
        self.dropout = float(dropout)
        self.arch_profile = arch_profile if arch_profile in ARCH_PROFILES else "COMPACT_REGULARIZED"
        self.pos_weight_mult = float(pos_weight_mult)
        self.max_grad_norm = float(max_grad_norm)
        self.patience = int(patience)
        self.min_delta = float(min_delta)
        self.min_epochs = int(min_epochs)
        self.seed = int(seed)

        self.model_: Optional[SpatioTemporalCNNLSTMNet] = None
        self.mean_temporal_attention_: Optional[List[float]] = None
        self.learning_curve_: List[Dict[str, float]] = []
        self.best_epoch_: int = self.epochs
        self.best_val_loss_: Optional[float] = None
        self.stopped_early_: bool = False
        self.trainable_params_count_: int = 0

    def fit(
        self,
        X_spatial: np.ndarray,
        X_temporal: np.ndarray,
        X_tabular: np.ndarray,
        y: np.ndarray,
        val_data: Optional[Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]] = None,
        epoch_callback: Optional[Callable[[int, float, float], None]] = None,
    ) -> "HybridCNNLSTMClassifier":
        """
        Entrena la red 2D-CNN + LSTM con AdamW, recorte de gradiente y, cuando `val_data` se provee,
        activa `ReduceLROnPlateau` + `EarlyStopping` restaurando exactamente `best_state_dict`.
        """
        torch.manual_seed(self.seed)
        np.random.seed(self.seed)

        prof = ARCH_PROFILES[self.arch_profile]
        self.model_ = SpatioTemporalCNNLSTMNet(
            spatial_channels=X_spatial.shape[1],
            temporal_features=X_temporal.shape[2],
            tabular_features=X_tabular.shape[1],
            cnn_mid=prof["cnn_mid"],
            cnn_dim=prof["cnn_dim"],
            lstm_hidden=prof["lstm_hidden"],
            attn_hidden=prof["attn_hidden"],
            mlp_layers=prof["mlp_layers"],
            dropout=self.dropout,
        )
        self.trainable_params_count_ = int(sum(p.numel() for p in self.model_.parameters() if p.requires_grad))

        pos_count = max(1.0, float(np.sum(y == 1)))
        neg_count = max(1.0, float(np.sum(y == 0)))
        pos_weight = torch.tensor([self.pos_weight_mult * (neg_count / pos_count)], dtype=torch.float32)

        criterion_train = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
        criterion_val = nn.BCEWithLogitsLoss()
        optimizer = torch.optim.AdamW(
            self.model_.parameters(),
            lr=self.learning_rate,
            weight_decay=self.weight_decay,
        )

        has_val = val_data is not None and len(val_data[3]) >= 5
        if has_val:
            scheduler_plateau = torch.optim.lr_scheduler.ReduceLROnPlateau(
                optimizer, mode="min", factor=0.5, patience=5, min_lr=1e-5
            )
            scheduler_cos = None
            vx_sp = torch.tensor(val_data[0], dtype=torch.float32)
            vx_tm = torch.tensor(val_data[1], dtype=torch.float32)
            vx_tb = torch.tensor(val_data[2], dtype=torch.float32)
            vy_t = torch.tensor(val_data[3], dtype=torch.float32)
            vy_np = np.asarray(val_data[3], dtype=int)
        else:
            scheduler_plateau = None
            scheduler_cos = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=max(1, self.epochs))

        g = torch.Generator()
        g.manual_seed(self.seed)
        dataset = TensorDataset(
            torch.tensor(X_spatial, dtype=torch.float32),
            torch.tensor(X_temporal, dtype=torch.float32),
            torch.tensor(X_tabular, dtype=torch.float32),
            torch.tensor(y, dtype=torch.float32),
        )
        # drop_last evita lotes unitarios (batch=1) que romperían BatchNorm1d
        drop_last = (len(dataset) % self.batch_size == 1) and (len(dataset) > self.batch_size)
        loader = DataLoader(dataset, batch_size=self.batch_size, shuffle=True, drop_last=drop_last, generator=g)

        best_val_loss = float("inf")
        best_val_pr = -1.0
        best_state = copy.deepcopy(self.model_.state_dict())
        best_ep = 1
        epochs_no_improve = 0
        self.learning_curve_ = []
        self.stopped_early_ = False

        for ep in range(1, self.epochs + 1):
            self.model_.train()
            running_loss = 0.0
            n_seen = 0
            for bx_sp, bx_tm, bx_tb, by in loader:
                if len(by) < 2:
                    continue
                optimizer.zero_grad()
                logits, _ = self.model_(bx_sp, bx_tm, bx_tb)
                loss = criterion_train(logits.view(-1), by.view(-1))
                loss.backward()
                if self.max_grad_norm > 0:
                    nn.utils.clip_grad_norm_(self.model_.parameters(), self.max_grad_norm)
                optimizer.step()
                running_loss += float(loss.item()) * len(by)
                n_seen += len(by)

            tr_loss_ep = running_loss / max(1, n_seen)
            curr_lr = float(optimizer.param_groups[0]["lr"])

            if has_val:
                self.model_.eval()
                with torch.no_grad():
                    v_logits, _ = self.model_(vx_sp, vx_tm, vx_tb)
                    v_loss = float(criterion_val(v_logits.view(-1), vy_t.view(-1)).item())
                    v_probs = torch.sigmoid(v_logits.view(-1)).numpy()
                    v_pr = (
                        float(average_precision_score(vy_np, v_probs))
                        if len(np.unique(vy_np)) >= 2
                        else float(1.0 - v_loss)
                    )
                scheduler_plateau.step(v_loss)
                self.learning_curve_.append(
                    {
                        "epoch": ep,
                        "train_loss": round(tr_loss_ep, 5),
                        "val_loss": round(v_loss, 5),
                        "val_pr_auc": round(v_pr, 5),
                        "learning_rate": round(curr_lr, 6),
                    }
                )

                if epoch_callback is not None:
                    epoch_callback(ep, v_pr, v_loss)

                improved = (best_val_loss - v_loss) > self.min_delta or (
                    abs(best_val_loss - v_loss) <= self.min_delta and v_pr > best_val_pr + 1e-4
                )
                if improved:
                    best_val_loss = v_loss
                    best_val_pr = v_pr
                    best_state = copy.deepcopy(self.model_.state_dict())
                    best_ep = ep
                    epochs_no_improve = 0
                else:
                    epochs_no_improve += 1

                if ep >= self.min_epochs and epochs_no_improve >= self.patience:
                    self.stopped_early_ = True
                    break
            else:
                scheduler_cos.step()
                self.learning_curve_.append(
                    {
                        "epoch": ep,
                        "train_loss": round(tr_loss_ep, 5),
                        "learning_rate": round(curr_lr, 6),
                    }
                )
                best_ep = ep

        if has_val:
            self.model_.load_state_dict(best_state)
            self.best_val_loss_ = round(best_val_loss, 5)
        self.best_epoch_ = best_ep

        # Registrar perfil medio de atención temporal en los 15 días con los mejores pesos restaurados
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
            probs_pos = torch.sigmoid(logits.view(-1)).numpy()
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
