import { Component, OnInit } from '@angular/core';
import { FormBuilder, FormGroup, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { AuthService } from '../../../services/auth.service';

@Component({
  selector: 'app-reset-password',
  templateUrl: './reset-password.component.html',
  styleUrl: './reset-password.component.css'
})
export class ResetPasswordComponent implements OnInit {

  form: FormGroup;
  loading = false;
  errorMessage = '';
  successMessage = '';
  token: string = '';

  constructor(
    private fb: FormBuilder,
    private route: ActivatedRoute,
    private router: Router,
    private authService: AuthService
  ) {
    this.form = this.fb.group({
      new_password: ['', [Validators.required, Validators.minLength(6)]]
    });
  }

  ngOnInit() {
    this.token = this.route.snapshot.queryParamMap.get('token') || '';
    if (!this.token) {
      this.errorMessage = 'Invalid or missing reset token.';
    }
  }

  onSubmit() {
    if (this.form.invalid || !this.token) return;

    this.loading = true;
    this.errorMessage = '';

    const payload = { token: this.token, ...this.form.value };

    this.authService.resetPassword(payload).subscribe({
      next: () => {
        this.loading = false;
        this.successMessage = 'Password reset successful. Redirecting to sign in...';
        setTimeout(() => this.router.navigate(['/signin']), 2000);
      },
      error: (err) => {
        this.loading = false;
        this.errorMessage = err.error?.detail || 'Something went wrong';
      }
    });
  }
}