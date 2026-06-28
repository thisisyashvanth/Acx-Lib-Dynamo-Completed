import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';

@Injectable({
  providedIn: 'root'
})
export class AuthService {

  // private baseUrl = 'http://localhost:8000/auth';
  private baseUrl = `${environment.apiUrl}/auth`


  constructor(private http: HttpClient) { }

  login(req: any): Observable<any> {
    return this.http.post(`${this.baseUrl}/login`, req);
  }

  signup(req: any) {
    return this.http.post(`${this.baseUrl}/signup`, req);
  }

  hrsignup(req: any) {
    return this.http.post(`${this.baseUrl}/hr-signup`, req);
  }

  forgotPassword(req: any): Observable<any> {
    return this.http.post(`${this.baseUrl}/forgot-password`, req);
  }

  resetPassword(req: any): Observable<any> {
    return this.http.post(`${this.baseUrl}/reset-password`, req);
  }

  getToken(): string | null {
    return localStorage.getItem('token');
  }

  getRole(): string | null {
    const token = this.getToken();
    if (!token) return null;

    const payload = JSON.parse(atob(token.split('.')[1]));
    return payload.role;
  }

  isHR(): boolean {
    return this.getRole() === 'HR';
  }

  isEmployee(): boolean {
    return this.getRole() === 'EMPLOYEE';
  }

  getUserId(): number | null {
    const token = this.getToken();
    if (!token) return null;

    const payload = JSON.parse(atob(token.split('.')[1]));
    return payload.user_id;
  }
}