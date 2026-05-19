from django.http import HttpResponse
from django.urls import path


def hello_world(_request):
    return HttpResponse("Hello, World!\n", content_type="text/plain")


urlpatterns = [
    path("", hello_world),
]
