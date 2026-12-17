from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("predictions", views.PredictionViewSet, basename="prediction")

urlpatterns = [
    path("health/", views.health),
    path("predict/", views.PredictView.as_view()),
    path("predict/batch/", views.BatchPredictView.as_view()),
    path("", include(router.urls)),
]
