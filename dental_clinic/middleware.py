import base64
import secrets


class SecurityHeadersMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        csp_nonce = base64.b64encode(secrets.token_bytes(18)).decode('ascii')
        request.csp_nonce = csp_nonce
        response = self.get_response(request)

        response.setdefault(
            'Content-Security-Policy',
            "default-src 'self'; "
            "base-uri 'self'; "
            "object-src 'none'; "
            "frame-ancestors 'none'; "
            "form-action 'self'; "
            "img-src 'self' data: https:; "
            f"script-src 'self' 'nonce-{csp_nonce}' https://cdn.jsdelivr.net "
            "https://www.google.com https://www.gstatic.com; "
            "script-src-attr 'none'; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com "
            "https://cdn.jsdelivr.net; "
            "font-src 'self' data: https://fonts.gstatic.com "
            "https://cdn.jsdelivr.net; "
            "frame-src 'self' https://www.google.com https://www.gstatic.com; "
            "connect-src 'self'",
        )
        response.setdefault('Cross-Origin-Opener-Policy', 'same-origin')
        response.setdefault('Cross-Origin-Resource-Policy', 'same-origin')
        resolver_match = getattr(request, 'resolver_match', None)
        identity_camera_views = {
            'accounts:signup',
            'accounts:identity_enrollment',
        }
        if (
            resolver_match
            and resolver_match.view_name in identity_camera_views
        ):
            response['Permissions-Policy'] = (
                'camera=(self), microphone=(), geolocation=()'
            )
        else:
            response.setdefault(
                'Permissions-Policy',
                'camera=(), microphone=(), geolocation=()',
            )
        response.setdefault('X-Content-Type-Options', 'nosniff')
        response.setdefault('X-Permitted-Cross-Domain-Policies', 'none')
        response.setdefault('Referrer-Policy',
                            'strict-origin-when-cross-origin')

        return response
