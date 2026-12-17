from django.db import transaction
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import (
    api_view, authentication_classes, permission_classes, throttle_classes,
)
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from . import ml
from .models import Prediction
from .serializers import BatchRequestSerializer, CustomerSerializer, PredictionSerializer

CHURN_THRESHOLD = 0.5


@transaction.atomic
def save_predictions(user, customers):
    """Score the customers and store one row each. All rows save or none do."""
    probabilities = ml.predict(customers)
    return [
        Prediction.objects.create(
            user=user,
            features=customer,
            churn_probability=p,
            will_churn=p >= CHURN_THRESHOLD,
            model_version=ml.MODEL_VERSION,
        )
        for customer, p in zip(customers, probabilities)
    ]


@extend_schema(responses={200: dict})
@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
@throttle_classes([])
def health(request):
    return Response({"status": "ok", "model_version": ml.MODEL_VERSION})


class PredictView(APIView):
    @extend_schema(request=CustomerSerializer, responses={201: PredictionSerializer})
    def post(self, request):
        serializer = CustomerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        prediction = save_predictions(request.user, [serializer.validated_data])[0]
        return Response(PredictionSerializer(prediction).data, status=status.HTTP_201_CREATED)


class BatchPredictView(APIView):
    @extend_schema(request=BatchRequestSerializer, responses={201: PredictionSerializer(many=True)})
    def post(self, request):
        serializer = BatchRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        rows = save_predictions(request.user, serializer.validated_data["customers"])
        return Response(PredictionSerializer(rows, many=True).data, status=status.HTTP_201_CREATED)


class PredictionViewSet(viewsets.ReadOnlyModelViewSet):
    """A user's own prediction history. Other users' rows are never visible."""

    serializer_class = PredictionSerializer
    filterset_fields = {
        "will_churn": ["exact"],
        "churn_probability": ["gte", "lte"],
        "created_at": ["gte", "lte"],
    }

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):  # schema generation has no user
            return Prediction.objects.none()
        return Prediction.objects.filter(user=self.request.user)
