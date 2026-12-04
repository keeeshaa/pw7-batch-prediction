"""Loads the California Housing dataset and splits it.

The train part is used to train the model.
The test part plays the role of "new data" that comes into the system
and has no labels — it is inserted into input_data for batch prediction.
"""

from sklearn.datasets import fetch_california_housing
from sklearn.model_selection import train_test_split

from db import FEATURES

RANDOM_STATE = 42


def load_split():
    # first run downloads the dataset (~400 KB) and caches it in ~/scikit_learn_data
    housing = fetch_california_housing(as_frame=True)
    X = housing.data[FEATURES]
    y = housing.target  # median house value in $100,000
    return train_test_split(X, y, test_size=0.2, random_state=RANDOM_STATE)


def load_new_data_pool():
    """Rows the model has never seen, without the target column."""
    _, X_test, _, _ = load_split()
    return X_test.reset_index(drop=True)
