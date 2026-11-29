from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer

from ml.models.regression import (
    create_regression_model,
)

from ml.models.classification import (
    create_classification_model,
)

from ml.models.multiclass import (
    create_multiclass_model,
)


# ==========================================================
# MODEL TYPE
# ==========================================================

def get_model_type(
    target_type,
    class_count=None,
):
    """
    Determine the appropriate model family.

    Returns:

        regression
        classification
        multiclass
    """

    if target_type == 'numeric':

        return 'regression'

    if target_type == 'categorical':

        if class_count is None:
            raise ValueError(
                'class_count is required for categorical '
                'targets.'
            )

        if class_count <= 2:
            return 'classification'

        return 'multiclass'

    raise ValueError(
        f'Unsupported target type: {target_type}'
    )


# ==========================================================
# MODEL CREATION
# ==========================================================


def create_forecasting_model(
    target_type,
    class_count=None,
):
    """
    Create a complete forecasting pipeline.

    Architecture:

        Input Features
             ↓
        SimpleImputer
             ↓
        Forecasting Model
    """

    model_type = get_model_type(
        target_type,
        class_count,
    )

    if model_type == 'regression':

        model = create_regression_model()

    elif model_type == 'classification':

        model = create_classification_model()

    elif model_type == 'multiclass':

        model = create_multiclass_model()

    else:

        raise ValueError(
            f'Unsupported model type: {model_type}'
        )

    return Pipeline(
        steps=[
            (
                'imputer',
                SimpleImputer(
                    strategy='median',
                    keep_empty_features=True,
                    add_indicator=True,
                ),
            ),
            (
                'model',
                model,
            ),
        ]
    )

