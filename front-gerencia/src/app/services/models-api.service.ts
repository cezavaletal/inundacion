import { Injectable, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, catchError, of, tap } from 'rxjs';
import { environment } from '../../environments/environment';

export interface ModelEntry {
  model_key: string;
  display_name: string;
  family: string;
  is_hybrid: boolean;
  version: string;
  metrics_test: {
    accuracy: number;
    precision: number;
    recall: number;
    f1_score: number;
    roc_auc: number;
    pr_auc: number;
  };
  is_selected_champion: boolean;
  selection_justification?: string;
  advantages?: string[];
  limitations?: string[];
  shap_global_importance?: Array<{
    feature_name: string;
    mean_abs_shap: number;
    importance_pct: number;
  }>;
}

export interface ModelsRegistryResponse {
  experiment_id: string;
  champion_model_key: string;
  champion_display_name: string;
  selection_justification: string;
  models: ModelEntry[];
}

@Injectable({
  providedIn: 'root',
})
export class ModelsApiService {
  championModel = signal<ModelEntry | null>(null);

  constructor(private http: HttpClient) {}

  getModels(): Observable<ModelsRegistryResponse | null> {
    return this.http
      .get<ModelsRegistryResponse>(`${environment.apiUrl}/models`)
      .pipe(
        tap((res) => {
          if (res?.models) {
            const champ = res.models.find((m) => m.is_selected_champion || m.model_key === res.champion_model_key);
            if (champ) this.championModel.set(champ);
          }
        }),
        catchError((err) => {
          console.warn('[ModelsApiService] Error al obtener modelos:', err);
          return of(null);
        })
      );
  }
}
