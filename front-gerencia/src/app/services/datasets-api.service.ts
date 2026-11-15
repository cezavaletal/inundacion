import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, catchError, of } from 'rxjs';
import { environment } from '../../environments/environment';

export interface DatasetItem {
  id: number;
  dataset_code: string;
  name: string;
  source_institution: string;
  data_origin: string;
  format: string;
  crs: string;
  spatial_resolution: string;
  temporal_coverage: string;
  license: string;
  row_count: number;
  quality_score: number;
  current_version: number;
  is_active_dataset: boolean;
  sha256_hash: string;
  updated_at: string;
}

export interface DatasetsResponse {
  predictor_variables_catalog: Array<{
    name: string;
    label: string;
    category: string;
    unit: string;
    source: string;
    expected_direction: string;
    description: string;
  }>;
  registered_datasets: DatasetItem[];
  processing_history: Array<{
    id: number;
    dataset_id: number;
    version_number: number;
    uploaded_by: string;
    sha256_hash: string;
    row_count: number;
    quality_score: number;
    processing_notes: string;
    created_at: string;
  }>;
}

@Injectable({
  providedIn: 'root',
})
export class DatasetsApiService {
  constructor(private http: HttpClient) {}

  getDatasets(): Observable<DatasetsResponse | null> {
    return this.http
      .get<DatasetsResponse>(`${environment.apiUrl}/datasets`)
      .pipe(
        catchError((err) => {
          console.warn('[DatasetsApiService] Error cargando catálogo de datasets:', err);
          return of(null);
        })
      );
  }
}

