from joblib import dump, load

from sklearn.preprocessing import OneHotEncoder
import os

encoder_path = os.path.join("models", "ahorro_encoder.joblib")

test_enc = load(encoder_path)

print(test_enc.feature_names_in_)