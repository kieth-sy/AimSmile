class SecurityHeadersMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        response.setdefault(
            'Content-Security-Policy',
            "default-src 'self'; "
            "base-uri 'self'; "
            "object-src 'none'; "
            "frame-ancestors 'none'; "
            "form-action 'self'; "
            "img-src 'self' data: https:; "
            "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net "
            "https://www.google.com https://www.gstatic.com; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com "
            "https://cdn.jsdelivr.net; "
            "font-src 'self' data: https://fonts.gstatic.com "
            "https://cdn.jsdelivr.net; "
            "frame-src 'self' https://www.google.com https://www.gstatic.com; "
            "connect-src 'self'",
        )
        response.setdefault('Cross-Origin-Opener-Policy', 'same-origin')
        response.setdefault('Cross-Origin-Resource-Policy', 'same-origin')
        response.setdefault('Permissions-Policy',
                            'camera=(), microphone=(), geolocation=()')
        response.setdefault('X-Content-Type-Options', 'nosniff')
        response.setdefault('X-Permitted-Cross-Domain-Policies', 'none')
        response.setdefault('Referrer-Policy',
                            'strict-origin-when-cross-origin')

        return response
