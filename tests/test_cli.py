"""Tests for the OpenML CLI."""

from types import SimpleNamespace

import pandas as pd
import pytest
from click.testing import CliRunner

import openml
from openml_cli import __version__
from openml_cli.cli import main


@pytest.fixture()
def runner() -> CliRunner:
    return CliRunner()


def test_version_command(runner: CliRunner) -> None:
    result = runner.invoke(main, ["version"])
    assert result.exit_code == 0
    assert __version__ in result.output


def test_version_option(runner: CliRunner) -> None:
    result = runner.invoke(main, ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.output


def test_help_option(runner: CliRunner) -> None:
    result = runner.invoke(main, ["--help"])
    assert result.exit_code == 0
    assert "OpenML command-line interface" in result.output


def test_flows_list_basic(monkeypatch, runner: CliRunner) -> None:
    flows_df = pd.DataFrame(
        {
            "id": [1, 2],
            "name": ["FlowA", "FlowB"],
            "version": ["1", "2"],
            "full_name": ["FlowA v1", "FlowB v2"],
            "external_version": ["1.0", "2.0"],
            "uploader": ["user", "user"],
        }
    )
    monkeypatch.setattr(openml.flows, "list_flows", lambda **_: flows_df)

    result = runner.invoke(main, ["flows", "list"])
    assert result.exit_code == 0
    assert "FlowA" in result.output


def test_flows_list_empty(monkeypatch, runner: CliRunner) -> None:
    monkeypatch.setattr(openml.flows, "list_flows", lambda **_: pd.DataFrame())

    result = runner.invoke(main, ["flows", "list"])
    assert result.exit_code == 0
    assert "No flows found" in result.output


def test_flows_info_invalid_id(runner: CliRunner) -> None:
    result = runner.invoke(main, ["flows", "info", "abc"])
    assert result.exit_code != 0
    assert "not a valid flow ID" in result.output


def test_flows_info_valid(monkeypatch, runner: CliRunner) -> None:
    class DummyFlow(SimpleNamespace):
        def __str__(self) -> str:  # noqa: D401
            return "OpenMLFlow(TestFlow)"

    mock_flow = DummyFlow(
        flow_id=10,
        name="TestFlow",
        parameters={"param": "value"},
        parameters_meta_info={"param": {"description": "desc", "data_type": "str"}},
        components={},
        tags=["tag"],
    )
    monkeypatch.setattr(openml.flows, "get_flow", lambda fid: mock_flow)

    result = runner.invoke(main, ["flows", "info", "10"])
    assert result.exit_code == 0
    assert "TestFlow" in result.output


def test_flows_search_no_results(monkeypatch, runner: CliRunner) -> None:
    flows_df = pd.DataFrame({"id": [1], "name": ["Other"], "version": ["1"]})
    monkeypatch.setattr(openml.flows, "list_flows", lambda **_: flows_df)

    result = runner.invoke(main, ["flows", "search", "Flow"])
    assert result.exit_code == 0
    assert "No flows found" in result.output


def test_datasets_list_basic(monkeypatch, runner: CliRunner) -> None:
    datasets_df = pd.DataFrame(
        {
            "did": [111],
            "name": ["Iris"],
            "status": ["active"],
            "format": ["ARFF"],
            "version": ["1"],
        }
    )
    monkeypatch.setattr(openml.datasets, "list_datasets", lambda **_: datasets_df)

    result = runner.invoke(main, ["datasets", "list"])
    assert result.exit_code == 0
    assert "Iris" in result.output


def test_datasets_info_invalid_id(runner: CliRunner) -> None:
    result = runner.invoke(main, ["datasets", "info", "xyz"])
    assert result.exit_code != 0
    assert "not a valid dataset ID" in result.output


def test_datasets_info_valid(monkeypatch, runner: CliRunner) -> None:
    mock_dataset = SimpleNamespace(
        dataset_id=123,
        name="Iris",
        version="1",
        format="ARFF",
        creator="Fisher",
        collection_date="1936",
        citation="Fisher 1936",
        description="Test dataset",
        qualities={"NumberOfInstances": 150},
    )
    monkeypatch.setattr(
        openml.datasets, "get_dataset", lambda did, download_data=False: mock_dataset
    )

    result = runner.invoke(main, ["datasets", "info", "123"])
    assert result.exit_code == 0
    assert "Iris" in result.output


def test_datasets_search_basic(monkeypatch, runner: CliRunner) -> None:
    datasets_df = pd.DataFrame({"did": [1], "name": ["Iris"], "status": ["active"]})
    monkeypatch.setattr(openml.datasets, "list_datasets", lambda **_: datasets_df)

    result = runner.invoke(main, ["datasets", "search", "iris"])
    assert result.exit_code == 0
    assert "Iris" in result.output


def test_datasets_search_no_results(monkeypatch, runner: CliRunner) -> None:
    datasets_df = pd.DataFrame({"did": [1], "name": ["Adult"], "status": ["active"]})
    monkeypatch.setattr(openml.datasets, "list_datasets", lambda **_: datasets_df)

    result = runner.invoke(main, ["datasets", "search", "iris"])
    assert result.exit_code == 0
    assert "No datasets found" in result.output


def test_tasks_list_basic(monkeypatch, runner: CliRunner) -> None:
    tasks_df = pd.DataFrame(
        {
            "task_id": [11],
            "name": ["TaskName"],
            "task_type": ["classification"],
            "did": [61],
            "data_name": ["Iris"],
        }
    )
    monkeypatch.setattr(openml.tasks, "list_tasks", lambda **_: tasks_df)

    result = runner.invoke(main, ["tasks", "list"])
    assert result.exit_code == 0
    assert "TaskName" in result.output


def test_tasks_list_empty(monkeypatch, runner: CliRunner) -> None:
    monkeypatch.setattr(openml.tasks, "list_tasks", lambda **_: pd.DataFrame())
    result = runner.invoke(main, ["tasks", "list"])
    assert result.exit_code == 0
    assert "No tasks found" in result.output


def test_tasks_info_invalid_id(runner: CliRunner) -> None:
    result = runner.invoke(main, ["tasks", "info", "abc"])
    assert result.exit_code != 0
    assert "not a valid task ID" in result.output


def test_tasks_info_valid(monkeypatch, runner: CliRunner) -> None:
    class DummyTask(SimpleNamespace):
        def get_dataset(self):
            return SimpleNamespace(dataset_id=61, name="Iris")

    mock_task = DummyTask(
        task_id=999,
        task_type="classification",
        dataset_id=61,
        target_name="class",
        estimation_procedure="10-fold Cross Validation",
    )

    monkeypatch.setattr(openml.tasks, "get_task", lambda tid: mock_task)

    result = runner.invoke(main, ["tasks", "info", "999"])
    assert result.exit_code == 0
    assert "Task ID" in result.output
    assert "Iris" in result.output


def test_tasks_search_no_results(monkeypatch, runner: CliRunner) -> None:
    tasks_df = pd.DataFrame({"task_id": [1], "name": ["Other"], "data_name": ["OtherDataset"]})
    monkeypatch.setattr(openml.tasks, "list_tasks", lambda **_: tasks_df)

    result = runner.invoke(main, ["tasks", "search", "classification"])
    assert result.exit_code == 0
    assert "No tasks found" in result.output
