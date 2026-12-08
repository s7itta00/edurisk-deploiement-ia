from django.urls import include, path

urlpatterns = [path("", include("diagnostic.urls"))]
