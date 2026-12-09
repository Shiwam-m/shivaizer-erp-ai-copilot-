import { Injectable } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable } from 'rxjs';
import {
  CopilotQueryResponse,
  ErpOverview,
  LoginResponse,
  UserProfile,
} from '../models/copilot.models';

@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly apiBase = 'http://localhost:8080/api';
  private readonly tokenKey = 'shivaizer_jwt';

  constructor(private readonly http: HttpClient) {}

  getToken(): string | null {
    return sessionStorage.getItem(this.tokenKey);
  }

  setToken(token: string): void {
    sessionStorage.setItem(this.tokenKey, token);
  }

  clearToken(): void {
    sessionStorage.removeItem(this.tokenKey);
  }

  private authHeaders(extraHeaders?: Record<string, string>): HttpHeaders {
    let headers = new HttpHeaders({
      Authorization: `Bearer ${this.getToken() ?? ''}`,
    });
    if (extraHeaders) {
      for (const [k, v] of Object.entries(extraHeaders)) {
        headers = headers.set(k, v);
      }
    }
    return headers;
  }

  login(username: string, password: string): Observable<LoginResponse> {
    return this.http.post<LoginResponse>(`${this.apiBase}/auth/login`, {
      username,
      password,
    });
  }

  me(): Observable<UserProfile> {
    return this.http.get<UserProfile>(`${this.apiBase}/auth/me`, {
      headers: this.authHeaders(),
    });
  }

  getOverview(): Observable<ErpOverview> {
    return this.http.get<ErpOverview>(`${this.apiBase}/erp/overview`, {
      headers: this.authHeaders(),
    });
  }

  getErpModule(
    module: 'inventory' | 'sales' | 'purchases' | 'vendors'
  ): Observable<Record<string, unknown>[]> {
    return this.http.get<Record<string, unknown>[]>(
      `${this.apiBase}/erp/${module}`,
      { headers: this.authHeaders() }
    );
  }

  getAuditLogs(): Observable<Record<string, unknown>[]> {
    return this.http.get<Record<string, unknown>[]>(
      `${this.apiBase}/audit/logs?limit=20`,
      { headers: this.authHeaders() }
    );
  }

  askCopilot(prompt: string): Observable<CopilotQueryResponse> {
    return this.http.post<CopilotQueryResponse>(
      `${this.apiBase}/copilot/ask`,
      { prompt },
      { headers: this.authHeaders() }
    );
  }

  testTenantSpoofHeader(targetTenantId: string): Observable<unknown> {
    return this.http.get(`${this.apiBase}/erp/overview`, {
      headers: this.authHeaders({ 'X-Tenant-Id': targetTenantId }),
    });
  }
}
