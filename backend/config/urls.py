from django.conf import settings
from django.http import FileResponse, Http404
from django.urls import include, path, re_path


def spa(request):
    """Every non-API address returns the React page."""
    index = settings.FRONTEND_DIST / "index.html"
    if not index.exists():
        raise Http404("Build the frontend first: cd frontend && npm run build")
    return FileResponse(index.open("rb"), content_type="text/html")


urlpatterns = [
    path("api/", include("todos.urls")),
    re_path(r"^(?!api/|static/).*$", spa),
]
