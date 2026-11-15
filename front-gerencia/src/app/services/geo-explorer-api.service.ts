import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable, catchError, of } from 'rxjs';
import { environment } from '../../environments/environment';

export interface GeoCell {
  cell_id: string;
  department: string;
  province?: string;
  district?: string;
  basin_code: string;
  basin_name: string;
  center_lat: number;
  center_lon: number;
  area_km2: number;
  probability: number;
  susceptibility_level: number;
  level_key: string;
  level_label: string;
  color_hex: string;
  elevation_m: number;
  slope_deg: number;
  twi: number;
  dist_river_m: number;
  precip_max_24h_mm: number;
  antecedent_precip_api_mm?: number;
  geometry?: {
    type: string;
    coordinates: number[][][];
  };
  exposure: {
    population_approx: number;
    dwellings_count: number;
    educational_institutions: number;
    health_establishments: number;
    roads_km: number;
    bridges_count: number;
    agricultural_area_ha: number;
  };
  top_shap_contributors?: Array<{
    variable: string;
    label: string;
    category: string;
    raw_value: number;
    unit: string;
    shap_contribution: number;
    impact_direction: string;
  }>;
}

export interface GeoRiverLine {
  basin_code: string;
  river_name: string;
  department: string;
  watershed_region: string;
  geometry: {
    type: string;
    coordinates: number[][]; // [lon, lat]
  };
}

export interface GeoHistoricalEvent {
  event_id: string;
  cell_id: string;
  event_date: string;
  year: number;
  department: string;
  province: string;
  district: string;
  basin_code: string;
  basin_name: string;
  lat: number;
  lon: number;
  precip_max_24h_mm: number;
  severity: string;
  affected_persons_est: number;
  damaged_dwellings_est: number;
}

export interface GeoBasinInfo {
  basin_code: string;
  basin_name: string;
  department: string;
  province: string;
  district: string;
  center_lat: number;
  center_lon: number;
  climate_regime?: string;
}

export interface GeoExplorerResponse {
  metadata: {
    executed_at: string;
    model_key: string;
    model_display_name: string;
    total_cells_evaluated: number;
    total_area_km2: number;
    high_and_very_high_cells: number;
    high_and_very_high_area_km2: number;
  };
  legend_5_levels: Array<{
    level: number;
    key: string;
    label: string;
    min_prob: number;
    max_prob: number;
    color_hex: string;
    description: string;
  }>;
  filters_catalog: {
    basins: GeoBasinInfo[];
    departments: string[];
    years: number[];
  };
  summary_metrics: {
    total_cells: number;
    total_area_km2: number;
    high_and_very_high_cells: number;
    high_and_very_high_area_km2: number;
    percentage_high_or_very_high: number;
  };
  cells: GeoCell[];
  river_lines: GeoRiverLine[];
  historical_events: GeoHistoricalEvent[];
}

@Injectable({
  providedIn: 'root',
})
export class GeoExplorerApiService {
  constructor(private http: HttpClient) {}

  getExplorerLayers(filters?: {
    basin?: string;
    department?: string;
    minLevel?: number;
    year?: number;
    modelKey?: string;
  }): Observable<GeoExplorerResponse | null> {
    let params = new HttpParams();
    if (filters?.basin && filters.basin !== 'TODAS' && filters.basin !== 'ALL') {
      params = params.set('basin_filter', filters.basin);
    }
    if (filters?.department && filters.department !== 'TODOS' && filters.department !== 'ALL') {
      params = params.set('department_filter', filters.department);
    }
    if (filters?.minLevel && filters.minLevel > 1) {
      params = params.set('susceptibility_min_level', filters.minLevel.toString());
    }
    if (filters?.year) {
      params = params.set('year_filter', filters.year.toString());
    }
    if (filters?.modelKey) {
      params = params.set('model_key', filters.modelKey);
    }

    return this.http
      .get<GeoExplorerResponse>(`${environment.apiUrl}/geo/explorer`, { params })
      .pipe(
        catchError((err) => {
          console.warn('[GeoExplorerApiService] Error al consultar capas:', err);
          return of(null);
        })
      );
  }

  analyzeExposure(basinFilter?: string, departmentFilter?: string): Observable<any> {
    const payload = {
      basin_filter: basinFilter || 'TODAS',
      department_filter: departmentFilter || 'TODOS',
    };
    return this.http
      .post<any>(`${environment.apiUrl}/exposure/analyze`, payload)
      .pipe(
        catchError((err) => {
          console.warn('[GeoExplorerApiService] Error en análisis de exposición:', err);
          return of(null);
        })
      );
  }
}
