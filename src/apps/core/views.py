from django.db import connection
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
from django.templatetags.static import static

from apps.catalog.services import active_categories_queryset, published_products_queryset
from apps.store_settings.models import StoreProfileSettings

SERVICE_WORKER_JS = """const CACHE_NAME = "art-gallery-static-v27";
const OFFLINE_URL = "/offline/";
const PRECACHE_URLS = [
  OFFLINE_URL,
  "/static/css/site.css",
  "/static/js/htmx.min.js",
  "/static/js/alpine.min.js",
  "/static/icons/icon-192.png"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(PRECACHE_URLS)).catch(() => {})
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") {
    return;
  }

  const url = new URL(req.url);
  if (url.origin !== self.location.origin) {
    return;
  }

  // Never intercept or cache authenticated, private, or dynamic HTML/media endpoints
  // (letting the browser handle 301/302 auth redirects natively on HTTPS/tunnels).
  const neverCachePrefixes = ["/admin/", "/accounts/", "/orders/", "/payments/", "/wishlist/", "/media/"];
  if (
    url.pathname === "/admin" ||
    neverCachePrefixes.some((prefix) => url.pathname.startsWith(prefix))
  ) {
    return;
  }

  // Static assets: cache-first with network fallback
  if (url.pathname.startsWith("/static/")) {
    event.respondWith(
      caches.match(req).then((cached) => {
        if (cached) {
          return cached;
        }
        return fetch(req).then((response) => {
          if (response && response.status === 200 && response.type === "basic") {
            const copy = response.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(req, copy)).catch(() => {});
          }
          return response;
        });
      })
    );
    return;
  }

  // Public page navigations: network-first with offline fallback (preserve redirects cleanly)
  if (req.mode === "navigate") {
    event.respondWith(
      fetch(req).catch(() => caches.match(OFFLINE_URL))
    );
  }
});
"""


def home(request: HttpRequest) -> HttpResponse:
    """Designed creator-gallery homepage with categories and featured published artworks."""
    categories = active_categories_queryset()
    featured_products = published_products_queryset()[:6]
    return render(
        request,
        "core/home.html",
        {
            "categories": categories,
            "featured_products": featured_products,
        },
    )


def health_check(request: HttpRequest) -> JsonResponse:
    """Basic application and database readiness check."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        cursor.fetchone()
    return JsonResponse({"status": "ok"})


def pwa_manifest(request: HttpRequest) -> JsonResponse:
    """Serve Web App Manifest dynamically using the configured store name."""
    profile = StoreProfileSettings.get_solo()
    store_name = (profile.store_name or "Art Gallery").strip()
    short_name = store_name[:12].strip() or "Art Gallery"
    manifest = {
        "id": "/",
        "name": store_name,
        "short_name": short_name,
        "description": "Creator-led handmade art gallery and studio storefront.",
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "orientation": "portrait-primary",
        "background_color": "#f8faf8",
        "theme_color": "#15803d",
        "icons": [
            {
                "src": static("icons/icon-192.png"),
                "sizes": "192x192",
                "type": "image/png",
                "purpose": "any maskable",
            },
            {
                "src": static("icons/icon-512.png"),
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "any maskable",
            },
        ],
        "shortcuts": [
            {
                "name": "Browse Gallery",
                "short_name": "Gallery",
                "url": "/gallery/",
                "icons": [{"src": static("icons/icon-192.png"), "sizes": "192x192", "type": "image/png"}],
            },
            {
                "name": "My Orders",
                "short_name": "Orders",
                "url": "/orders/",
                "icons": [{"src": static("icons/icon-192.png"), "sizes": "192x192", "type": "image/png"}],
            },
            {
                "name": "Seller Admin",
                "short_name": "Admin",
                "url": "/admin/",
                "icons": [{"src": static("icons/icon-192.png"), "sizes": "192x192", "type": "image/png"}],
            },
        ],
    }
    response = JsonResponse(manifest, content_type="application/manifest+json")
    response["Cache-Control"] = "no-cache"
    return response


def pwa_admin_manifest(request: HttpRequest) -> JsonResponse:
    """Serve dedicated Seller Admin Web App Manifest starting directly at /admin/."""
    profile = StoreProfileSettings.get_solo()
    store_name = (profile.store_name or "Art Gallery").strip()
    manifest = {
        "id": "/admin/",
        "name": f"{store_name} Admin",
        "short_name": "Gallery Admin",
        "description": "Creator administration console for catalogue, orders, payments, and analytics.",
        "start_url": "/admin/",
        "scope": "/",
        "display": "standalone",
        "orientation": "portrait-primary",
        "background_color": "#f8faf8",
        "theme_color": "#15803d",
        "icons": [
            {
                "src": static("icons/icon-192.png"),
                "sizes": "192x192",
                "type": "image/png",
                "purpose": "any maskable",
            },
            {
                "src": static("icons/icon-512.png"),
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "any maskable",
            },
        ],
        "shortcuts": [
            {
                "name": "Orders & Quotes",
                "short_name": "Orders",
                "url": "/admin/orders/order/",
                "icons": [{"src": static("icons/icon-192.png"), "sizes": "192x192", "type": "image/png"}],
            },
            {
                "name": "Add Product",
                "short_name": "New Art",
                "url": "/admin/catalog/product/add/",
                "icons": [{"src": static("icons/icon-192.png"), "sizes": "192x192", "type": "image/png"}],
            },
            {
                "name": "Payment Submissions",
                "short_name": "Payments",
                "url": "/admin/payments/paymentsubmission/",
                "icons": [{"src": static("icons/icon-192.png"), "sizes": "192x192", "type": "image/png"}],
            },
            {
                "name": "Creator Analytics",
                "short_name": "Analytics",
                "url": "/admin/analytics/",
                "icons": [{"src": static("icons/icon-192.png"), "sizes": "192x192", "type": "image/png"}],
            },
        ],
    }
    response = JsonResponse(manifest, content_type="application/manifest+json")
    response["Cache-Control"] = "no-cache"
    return response


def pwa_service_worker(request: HttpRequest) -> HttpResponse:
    """Serve root-scoped, security-safe Service Worker (never caches private/auth routes)."""
    response = HttpResponse(SERVICE_WORKER_JS, content_type="application/javascript")
    response["Cache-Control"] = "no-cache"
    response["Service-Worker-Allowed"] = "/"
    return response


def pwa_offline(request: HttpRequest) -> HttpResponse:
    """Clean offline fallback screen when the device has no network."""
    return render(request, "core/offline.html")
