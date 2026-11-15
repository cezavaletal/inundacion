import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, catchError, of } from 'rxjs';
import { environment } from '../../environments/environment';

export interface ReportItem {
  id?: number;
  report_code: string;
  title: string;
  format: string;
  created_at: string;
  sha256_hash: string;
  basin_filter?: string;
  department_filter?: string;
  file_size_bytes?: number;
}

@Injectable({
  providedIn: 'root',
})
export class ReportsApiService {
  constructor(private http: HttpClient) {}

  getReports(): Observable<ReportItem[]> {
    return this.http.get<ReportItem[]>(`${environment.apiUrl}/reports`).pipe(
      catchError((err) => {
        console.warn('[ReportsApiService] Error al listar reportes:', err);
        return of([]);
      })
    );
  }

  downloadReportFile(reportCode: string, format: 'pdf' | 'docx' | 'xlsx'): void {
    const url = `${environment.apiUrl}/reports/${reportCode}/download/${format}`;
    this.http.get(url, { responseType: 'blob' }).subscribe({
      next: (blob) => {
        const a = document.createElement('a');
        const objectUrl = URL.createObjectURL(blob);
        a.href = objectUrl;
        a.download = `${reportCode}.${format}`;
        a.click();
        URL.revokeObjectURL(objectUrl);
      },
      error: (err) => {
        console.error(`[ReportsApiService] Error al descargar reporte ${reportCode}:`, err);
        alert(`No se pudo descargar el reporte ${reportCode}.${format}. Verifique que el archivo exista en el backend.`);
      },
    });
  }
}
