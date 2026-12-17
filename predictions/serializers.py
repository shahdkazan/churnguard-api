from rest_framework import serializers

from .models import Prediction

YES_NO = ["Yes", "No"]
YES_NO_NOINET = ["Yes", "No", "No internet service"]


class CustomerSerializer(serializers.Serializer):
    tenure = serializers.IntegerField(min_value=0, max_value=100)
    MonthlyCharges = serializers.FloatField(min_value=0)
    TotalCharges = serializers.FloatField(min_value=0)
    SeniorCitizen = serializers.ChoiceField(choices=[0, 1])
    Contract = serializers.ChoiceField(choices=["Month-to-month", "One year", "Two year"])
    InternetService = serializers.ChoiceField(choices=["DSL", "Fiber optic", "No"])
    PaymentMethod = serializers.ChoiceField(
        choices=[
            "Electronic check", "Mailed check",
            "Bank transfer (automatic)", "Credit card (automatic)",
        ]
    )
    PaperlessBilling = serializers.ChoiceField(choices=YES_NO)
    TechSupport = serializers.ChoiceField(choices=YES_NO_NOINET)
    OnlineSecurity = serializers.ChoiceField(choices=YES_NO_NOINET)


class BatchRequestSerializer(serializers.Serializer):
    customers = CustomerSerializer(many=True, allow_empty=False, max_length=100)


class PredictionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Prediction
        fields = ["id", "features", "churn_probability", "will_churn", "model_version", "created_at"]
        read_only_fields = fields
