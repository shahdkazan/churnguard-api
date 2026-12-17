from functools import lru_cache

import joblib
import pandas as pd
from django.conf import settings

MODEL_VERSION = "1.0.0"


@lru_cache(maxsize=1)
def get_model():
    return joblib.load(settings.BASE_DIR / "artifacts" / "churn_model.joblib")


def predict(rows: list[dict]) -> list[float]:
    """Return the churn probability for each feature dict."""
    return get_model().predict_proba(pd.DataFrame(rows))[:, 1].tolist()
