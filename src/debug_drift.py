import joblib
import pandas as pd
from evidently import Report
from evidently.core.datasets import Dataset, DataDefinition
from evidently.ui.workspace import Workspace
from evidently.presets import DataDriftPreset
import logging
import datetime

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def load_data(path: str) -> pd.DataFrame:
    """
    Load data from a Parquet file.
    """
    return pd.read_parquet(path)

def load_model(path: str):
    """
    Load a pre-trained machine learning model from disk.
    """
    with open(path, 'rb') as f_in:
        return joblib.load(f_in)

def prepare_data(df: pd.DataFrame, num_features: list, cat_features: list) -> pd.DataFrame:
    """
    Prepare the input data by filtering and selecting features.
    """
    filtered_data = df.loc[(df.lpep_pickup_datetime >= datetime.datetime(2022, 2, 2, 0, 0)) &
                            (df.lpep_pickup_datetime < datetime.datetime(2022, 2, 3, 0, 0))].copy()
    return filtered_data[num_features + cat_features]

def add_prediction_column(model, df: pd.DataFrame) -> pd.DataFrame:
    """
    Add a 'prediction' column to the DataFrame using the provided model.
    """
    df['prediction'] = model.predict(df.fillna(0))
    return df

def create_and_run_drift_report(ref_data, curr_data, definition, save_file=True) -> Report:
    """
    Create and run a unified Data Drift report (including tests) using Evidently.
    """
    # Wrap pandas DataFrames into Dataset objects
    reference_dataset = Dataset.from_pandas(ref_data, data_definition=definition)
    current_dataset = Dataset.from_pandas(curr_data, data_definition=definition)

    # Initialize Report with DataDriftPreset and include_tests=True to unify report/tests
    report = Report(metrics=[
        DataDriftPreset(),
    ], include_tests=True)

    # Run the report and return the snapshot
    snapshot = report.run(current_data=current_dataset, reference_data=reference_dataset)

    if save_file:
        snapshot.save_html("data_drift_report.html")

    return snapshot

def add_report_to_workspace(workspace_name: str, project_name: str, project_description: str, snapshot):
    """
    Adds a snapshot to a workspace.
    """
    workspace = Workspace.create(workspace_name)
    projects = workspace.search_project(project_name)
    if not projects:
        project = workspace.create_project(project_name)
        project.description = project_description
    else:
        project = projects[0]

    # add_run replaces add_snapshot in modern API
    workspace.add_run(project.id, snapshot)

if __name__ == "__main__":
    # Constants for workspace and project details
    WORKSPACE_NAME = "NYC-monitoring-workspace"
    PROJECT_NAME = "monitoring_test_suite_and_report"
    PROJECT_DESCRIPTION = "Evidently Dashboards"

    # Define file paths
    reference_data_path = 'data/reference.parquet'
    current_data_path = 'data/green_tripdata_2022-02.parquet'
    model_path = 'models/lin_reg.bin'

    # Data labeling
    target = "duration_min"
    num_features = ["passenger_count", "trip_distance", "fare_amount", "total_amount"]
    cat_features = ["PULocationID", "DOLocationID"]

    # Modern DataDefinition configuration
    definition = DataDefinition(
        numerical_columns=num_features + ['prediction'],
        categorical_columns=cat_features
    )

    logging.info('Loading datasets...')
    current_data = load_data(current_data_path)
    reference_data = load_data(reference_data_path)
    logging.info('Data loaded successfully.')

    logging.info('Loading the model...')
    model = load_model(model_path)
    logging.info('Model loaded successfully.')

    logging.info('Filtering current data...')
    problematic_data = prepare_data(current_data, num_features, cat_features)
    logging.info('Data prepared successfully.')

    logging.info('Computing predictions...')
    problematic_data = add_prediction_column(model, problematic_data)
    logging.info('Predictions computed successfully.')

    logging.info('Creating and running unified drift report...')
    snapshot = create_and_run_drift_report(reference_data, problematic_data, definition)
    logging.info('Report generated successfully.')

    logging.info('Adding report to workspace...')
    add_report_to_workspace(WORKSPACE_NAME, PROJECT_NAME, PROJECT_DESCRIPTION, snapshot)
    logging.info('Report added to workspace.')
