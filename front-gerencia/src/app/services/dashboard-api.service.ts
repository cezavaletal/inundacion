import { Injectable, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, catchError, of, tap } from 'rxjs';
import { environment } from '../../environments/environment';

export interface DashboardSummaryResponse {
  kpis: {
    total_historical_events: number;
    total_analyzed_zones: number;
    total_surface_km2: number;
    high_and_very_high_surface_km2: number;
    high_and_very_high_zones_count: number;
    predictions_generated_count: number;
    last_dataset_update: string;
    data_origin: string;
    data_disclaimer: string;
  };
  active_ai_model: {
    model_key: string;
    display_name: string;
    family: string;
    version: string;
    metrics_test: {
      accuracy: number;
      precision: number;
      recall: number;
      f1_score: number;
      roc_auc: number;
      pr_auc: number;
      brier_score?: number;
    };
    selection_justification?: string;
  };
  surface_by_susceptibility_level: Array<{
    level_id: number;
    level_name: string;
    hex_color: string;
    cell_count: number;
    percentage: number;
    surface_km2?: number;
  }>;
  exposure_distribution: {
    total_exposed_elements: number;
    population_estimate?: number;
    critical_infrastructure?: number;
    hospitals_count?: number;
    schools_count?: number;
    roads_km?: number;
    bridges_count?: number;
    agricultural_surface_ha?: number;
  };
  exposure_by_basin: Array<any>;
  temporal_evolution: Array<{
    year: number;
    event_count: number;
    severe_events?: number;
  }>;
  basin_summary: Array<any>;
  top_shap_variables: Array<any>;
}

@Injectable({
  providedIn: 'root',
})
export class DashboardApiService {
  isLiveApi = signal<boolean>(false);
  lastSummary = signal<DashboardSummaryResponse | null>(null);

  constructor(private http: HttpClient) {}

  getSummary(): Observable<DashboardSummaryResponse | null> {
    return this.http
      .get<DashboardSummaryResponse>(`${environment.apiUrl}/dashboard/summary`)
      .pipe(
        tap((data) => {
          this.isLiveApi.set(true);
          this.lastSummary.set(data);
        }),
        catchError((err) => {
          console.warn('[DashboardApiService] Backend FastAPI no disponible en ' + environment.apiUrl + ':', err?.message || err);
          this.isLiveApi.set(false);
          return of(null);
        })
      );
  }
}
