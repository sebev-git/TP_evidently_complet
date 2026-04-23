from evidently.core.datasets import Dataset, DataDefinition
from evidently import Report
from evidently.metrics import ValueDrift, DriftedColumnsCount, DatasetMissingValueCount

def generate_report(train_data, val_data, num_features, cat_features):
    # Define the data definition (modern version of column mapping)
    # Ensure 'prediction' is treated as a numerical column for drift calculation
    definition = DataDefinition(
        numerical_columns=num_features + (['prediction'] if 'prediction' not in num_features else []),
        categorical_columns=cat_features
    )

    # Wrap pandas DataFrames into Dataset objects
    reference_dataset = Dataset.from_pandas(train_data, data_definition=definition)
    current_dataset = Dataset.from_pandas(val_data, data_definition=definition)

    # Initialize the Evidently report
    report = Report(metrics=[
        ValueDrift(column='prediction'),
        DriftedColumnsCount(),
        DatasetMissingValueCount()
    ])

    # Run the report on the Dataset objects and return the snapshot
    return report.run(reference_data=reference_dataset, current_data=current_dataset)

if __name__ == "__main__":
    pass