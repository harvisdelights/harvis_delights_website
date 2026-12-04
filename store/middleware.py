class BrowserSecurityHeadersMiddleware:
    """Add low-risk browser protections without affecting Razorpay checkout."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        # A strict CSP requires a separate tested allow-list for Razorpay's
        # hosted checkout and the storefront's current inline scripts.
        response.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=(), browsing-topics=()",
        )
        return response
