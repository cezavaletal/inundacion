import { Injectable, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, tap, catchError, of } from 'rxjs';
import { environment } from '../../environments/environment';

export interface UserSession {
  username: string;
  role: string;
  fullName?: string;
  token?: string;
}

@Injectable({
  providedIn: 'root',
})
export class AuthService {
  private readonly TOKEN_KEY = 'sipgi_access_token';
  private readonly USER_KEY = 'sipgi_user_session';

  currentUser = signal<UserSession>({
    username: 'admin',
    role: 'Directorio Ejecutivo',
    fullName: 'Directorio General CENEPRED / INDECI',
  });

  constructor(private http: HttpClient) {
    this.restoreSession();
    // Autenticación automática transparente de fondo (sin interfaz de login)
    this.silentLogin();
  }

  get token(): string | null {
    return localStorage.getItem(this.TOKEN_KEY);
  }

  get isAuthenticated(): boolean {
    return true; // Acceso directo e irrestricto al portal gerencial
  }

  silentLogin(): void {
    if (!this.token) {
      this.login('admin', 'Admin2026!').subscribe();
    }
  }

  login(username: string = 'admin', password: string = 'Admin2026!'): Observable<any> {
    return this.http
      .post<any>(`${environment.apiUrl}/auth/login`, { username, password })
      .pipe(
        tap((res) => {
          if (res?.access_token) {
            localStorage.setItem(this.TOKEN_KEY, res.access_token);
            const user: UserSession = {
              username: res.user?.username || username,
              role: res.user?.role || 'Directorio Ejecutivo',
              fullName: res.user?.full_name || 'Directorio General CENEPRED / INDECI',
              token: res.access_token,
            };
            localStorage.setItem(this.USER_KEY, JSON.stringify(user));
            this.currentUser.set(user);
          }
        }),
        catchError((err) => {
          console.warn('[AuthService] Usando sesión offline por defecto:', err);
          return of(null);
        })
      );
  }

  logout(): void {
    // Modo gerencial: No expulsa a pantalla de login
    localStorage.removeItem(this.TOKEN_KEY);
    localStorage.removeItem(this.USER_KEY);
    this.silentLogin();
  }

  private restoreSession(): void {
    const raw = localStorage.getItem(this.USER_KEY);
    if (raw) {
      try {
        const u = JSON.parse(raw);
        this.currentUser.set(u);
      } catch {
        // ignore
      }
    }
  }
}
