/**
 * Firebase Authentication Helper Script for Velora Store
 * Handles Firebase Web SDK initialization, Email Password Reset, and Verification helpers.
 */

document.addEventListener('DOMContentLoaded', function () {
    const config = window.FIREBASE_CONFIG || (typeof FIREBASE_CONFIG !== 'undefined' ? FIREBASE_CONFIG : null);

    // Initialize Firebase Web SDK
    if (config && config.apiKey) {
        if (typeof firebase !== 'undefined' && !firebase.apps.length) {
            firebase.initializeApp(config);
        }
    } else {
        console.warn('Firebase configuration is empty or pending. Using backend email verification links.');
    }

    // Forgot Password Form Handler
    const forgotForm = document.getElementById('forgotPasswordForm');
    const forgotEmailInput = document.getElementById('forgotEmailInput');
    const forgotSubmitBtn = document.getElementById('forgotSubmitBtn');
    const forgotAlert = document.getElementById('forgotAlert');

    if (forgotForm && forgotEmailInput && forgotSubmitBtn) {
        forgotForm.addEventListener('submit', function (e) {
            const email = forgotEmailInput.value.trim();
            if (!email) return;

            if (typeof firebase !== 'undefined' && firebase.apps && firebase.apps.length && config && config.apiKey) {
                // If Firebase Auth is active, trigger Firebase Password Reset Email
                forgotSubmitBtn.disabled = true;
                forgotSubmitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin me-1"></i> Sending...';

                firebase.auth().sendPasswordResetEmail(email)
                    .then(function () {
                        console.log('Firebase password reset email sent to:', email);
                        if (forgotAlert) {
                            forgotAlert.className = 'alert alert-success py-2 px-3 small mt-3';
                            forgotAlert.innerHTML = 'Password reset link has been sent to your email address.';
                            forgotAlert.classList.remove('d-none');
                        }
                    })
                    .catch(function (error) {
                        console.warn('Firebase Password Reset Note:', error.message);
                    })
                    .finally(function () {
                        forgotSubmitBtn.disabled = false;
                        forgotSubmitBtn.innerHTML = 'Send Reset Link <i class="fa-solid fa-paper-plane ms-1"></i>';
                    });
            }
        });
    }

    // Resend Verification Email Cooldown Handler
    const resendVerificationBtn = document.getElementById('btnResendVerification');
    const resendStatusAlert = document.getElementById('resendStatusAlert');

    if (resendVerificationBtn) {
        let cooldown = false;
        resendVerificationBtn.addEventListener('click', function () {
            if (cooldown) return;

            cooldown = true;
            resendVerificationBtn.disabled = true;
            let count = 60;
            const originalText = resendVerificationBtn.innerHTML;

            const timer = setInterval(() => {
                count--;
                resendVerificationBtn.innerHTML = `Resend in ${count}s`;
                if (count <= 0) {
                    clearInterval(timer);
                    cooldown = false;
                    resendVerificationBtn.disabled = false;
                    resendVerificationBtn.innerHTML = originalText;
                }
            }, 1000);

            if (resendStatusAlert) {
                resendStatusAlert.className = 'alert alert-info py-2 px-3 small mt-2';
                resendStatusAlert.innerHTML = 'Sending a new verification link to your email...';
                resendStatusAlert.classList.remove('d-none');
            }
        });
    }
});
