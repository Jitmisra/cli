"""Main CLI entry point for OpenML."""

from __future__ import annotations

import sys
from typing import Any

import click
import openml
import pandas as pd

from openml_cli import __version__


def _echo_table(df, entity_label: str) -> None:
    click.echo(f"\nFound {len(df)} {entity_label}(s):\n")
    click.echo(df.to_string(index=False))


def _echo_compact_flows(df, verbose: bool) -> None:
    click.echo(f"\nFound {len(df)} flow(s):\n")
    for _, row in df.iterrows():
        name = row.get("name", "unknown")
        fid = row.get("id", row.get("flow_id", "unknown"))
        version = row.get("version", "unknown")
        click.echo(f"ID: {fid:>6} | {name:<40} | Version: {version}")
        if verbose:
            full_name = row.get("full_name", "unknown")
            uploader = row.get("uploader", "unknown")
            external = row.get("external_version", "unknown")
            click.echo(f"      Full Name: {full_name}")
            click.echo(f"      External Version: {external}")
            click.echo(f"      Uploader: {uploader}")
            click.echo()


def _echo_compact_datasets(df, verbose: bool) -> None:
    click.echo(f"\nFound {len(df)} dataset(s):\n")
    for _, row in df.iterrows():
        name = row.get("name", "unknown")
        did = row.get("did", row.get("id", "unknown"))
        status = row.get("status", "unknown")
        click.echo(f"ID: {did:>6} | {name:<40} | Status: {status}")
        if verbose:
            format_ = row.get("format", "unknown")
            version = row.get("version", "unknown")
            click.echo(f"      Format: {format_}")
            click.echo(f"      Version: {version}")
            click.echo()


def _echo_compact_tasks(df, verbose: bool) -> None:
    click.echo(f"\nFound {len(df)} task(s):\n")
    for _, row in df.iterrows():
        task_id = row.get("task_id", "unknown")
        name = row.get("name", row.get("task_name", "unknown"))
        task_type = row.get("task_type", row.get("task_type_id", "unknown"))
        click.echo(f"ID: {task_id:>6} | {name:<40} | Type: {task_type}")
        if verbose:
            dataset_id = row.get("did", row.get("data_id", "unknown"))
            dataset_name = row.get("data_name", "unknown")
            status = row.get("status", "unknown")
            click.echo(f"      Dataset: {dataset_name} (ID {dataset_id})")
            click.echo(f"      Status : {status}")
            click.echo()


def _validate_int(value: str, label: str) -> int:
    try:
        return int(value)
    except ValueError as exc:
        raise click.ClickException(f"Error: '{value}' is not a valid {label}.") from exc


@click.group()
@click.version_option(version=__version__, prog_name="openml")
def main() -> None:
    """OpenML command-line interface."""


@main.command()
def version() -> None:
    """Display the version of the OpenML CLI."""
    click.echo(f"openml-cli version {__version__}")


@main.group(help="Flow-related commands.")
def flows() -> None:
    """Flow subcommands."""


@flows.command("list", help="List flows from OpenML.")
@click.option("--offset", type=int, default=None, help="Number of flows to skip.")
@click.option("--size", type=int, default=None, help="Maximum number of flows to return.")
@click.option("--tag", type=str, default=None, help="Filter flows by tag.")
@click.option("--uploader", type=str, default=None, help="Filter flows by uploader ID.")
@click.option(
    "--format",
    "output_format",
    type=click.Choice(["compact", "table"]),
    default="compact",
    show_default=True,
    help="Output format.",
)
@click.option("--verbose", is_flag=True, help="Show detailed flow information.")
def flows_list(
    offset: int | None,
    size: int | None,
    tag: str | None,
    uploader: str | None,
    output_format: str,
    verbose: bool,
) -> None:
    """List flows."""
    try:
        flows_df = openml.flows.list_flows(
            offset=offset,
            size=size,
            tag=tag,
            uploader=uploader,
        )
    except Exception as exc:  # noqa: BLE001
        raise click.ClickException(f"Error listing flows: {exc}") from exc

    if flows_df.empty:
        click.echo("No flows found matching the criteria.")
        return

    if output_format == "table":
        _echo_table(flows_df, "flow")
    else:
        _echo_compact_flows(flows_df, verbose)


@flows.command("info", help="Show details for a specific flow.")
@click.argument("flow_id")
def flows_info(flow_id: str) -> None:
    """Display detailed information about a flow."""
    numeric_flow_id = _validate_int(flow_id, "flow ID")
    try:
        flow = openml.flows.get_flow(numeric_flow_id)
    except Exception as exc:  # noqa: BLE001
        raise click.ClickException(f"Error retrieving flow information: {exc}") from exc

    click.echo(flow)

    if flow.parameters:
        click.echo("\nParameters:")
        for name, value in flow.parameters.items():
            meta = flow.parameters_meta_info.get(name, {})
            desc = meta.get("description", "No description provided.")
            dtype = meta.get("data_type", "unknown")
            click.echo(f"  {name}: {value} ({dtype})")
            if desc:
                click.echo(f"    Description: {desc}")
    if flow.components:
        click.echo(f"\nComponents: {len(flow.components)}")
        for name, component in flow.components.items():
            component_id = component.flow_id if component.flow_id is not None else "Not uploaded"
            click.echo(f"  {name}: Flow ID {component_id}")
    if flow.tags:
        click.echo(f"\nTags: {', '.join(flow.tags)}")


@flows.command("search", help="Search for flows by name.")
@click.argument("query")
@click.option("--max-results", type=int, default=1000, show_default=True, help="Maximum results.")
@click.option("--tag", type=str, default=None, help="Filter flows by tag before searching.")
@click.option("--verbose", is_flag=True, help="Show detailed flow information.")
def flows_search(query: str, max_results: int, tag: str | None, verbose: bool) -> None:
    """Search flows by name."""
    try:
        flows_df = openml.flows.list_flows(offset=0, size=max_results, tag=tag)
    except Exception as exc:  # noqa: BLE001
        raise click.ClickException(f"Error searching flows: {exc}") from exc

    if flows_df.empty:
        click.echo("No flows found.")
        return

    query_lower = query.lower()
    name_series = flows_df["name"].astype(str).str.lower()
    matching = flows_df[name_series.str.contains(query_lower, na=False)]

    if matching.empty:
        click.echo(f"No flows found matching '{query}'.")
        return

    _echo_compact_flows(matching, verbose)


@main.group(help="Dataset-related commands.")
def datasets() -> None:
    """Dataset subcommands."""


@datasets.command("list", help="List datasets from OpenML.")
@click.option("--offset", type=int, default=None, help="Number of datasets to skip.")
@click.option("--size", type=int, default=None, help="Maximum number of datasets to return.")
@click.option("--status", type=str, default=None, help="Filter datasets by status.")
@click.option("--tag", type=str, default=None, help="Filter datasets by tag.")
@click.option("--name", type=str, default=None, help="Filter datasets by (partial) name.")
@click.option(
    "--format",
    "output_format",
    type=click.Choice(["compact", "table"]),
    default="compact",
    show_default=True,
    help="Output format.",
)
@click.option("--verbose", is_flag=True, help="Show detailed dataset information.")
def datasets_list(
    offset: int | None,
    size: int | None,
    status: str | None,
    tag: str | None,
    name: str | None,
    output_format: str,
    verbose: bool,
) -> None:
    """List datasets."""
    try:
        datasets_df = openml.datasets.list_datasets(
            offset=offset,
            size=size,
            status=status,
            tag=tag,
            data_name=name,
        )
    except Exception as exc:  # noqa: BLE001
        raise click.ClickException(f"Error listing datasets: {exc}") from exc

    if datasets_df.empty:
        click.echo("No datasets found.")
        return

    if output_format == "table":
        _echo_table(datasets_df, "dataset")
    else:
        _echo_compact_datasets(datasets_df, verbose)


@datasets.command("info", help="Show details for a specific dataset.")
@click.argument("dataset_id")
def datasets_info(dataset_id: str) -> None:
    """Display detailed information about a dataset."""
    numeric_dataset_id = _validate_int(dataset_id, "dataset ID")
    try:
        dataset = openml.datasets.get_dataset(numeric_dataset_id, download_data=False)
    except Exception as exc:  # noqa: BLE001
        raise click.ClickException(f"Error retrieving dataset information: {exc}") from exc

    metadata = [
        ("Dataset ID", dataset.dataset_id),
        ("Name", dataset.name),
        ("Version", getattr(dataset, "version", None)),
        ("Format", getattr(dataset, "format", None)),
        ("Creator", getattr(dataset, "creator", None)),
        ("Collected", getattr(dataset, "collection_date", None)),
        ("Citation", getattr(dataset, "citation", None)),
    ]

    for label, field_value in metadata:
        if field_value:
            click.echo(f"{label:<10}: {field_value}")

    if dataset.description:
        click.echo("\nDescription:\n")
        click.echo(dataset.description)

    if dataset.qualities:
        click.echo("\nQualities:")
        for key, quality_value in sorted(dataset.qualities.items()):
            click.echo(f"  {key}: {quality_value}")


@datasets.command("search", help="Search for datasets by name.")
@click.argument("query")
@click.option("--max-results", type=int, default=1000, show_default=True, help="Maximum results.")
@click.option("--tag", type=str, default=None, help="Filter datasets by tag before searching.")
@click.option("--verbose", is_flag=True, help="Show detailed dataset information.")
def datasets_search(query: str, max_results: int, tag: str | None, verbose: bool) -> None:
    """Search datasets by name."""
    try:
        datasets_df = openml.datasets.list_datasets(offset=0, size=max_results, tag=tag)
    except Exception as exc:  # noqa: BLE001
        raise click.ClickException(f"Error searching datasets: {exc}") from exc

    if datasets_df.empty:
        click.echo("No datasets found.")
        return

    query_lower = query.lower()
    name_series = datasets_df["name"].astype(str).str.lower()
    matching = datasets_df[name_series.str.contains(query_lower, na=False)]

    if matching.empty:
        click.echo(f"No datasets found matching '{query}'.")
        return

    _echo_compact_datasets(matching, verbose)


@main.group(help="Task-related commands.")
def tasks() -> None:
    """Task subcommands."""


@tasks.command("list", help="List tasks from OpenML.")
@click.option("--offset", type=int, default=None, help="Number of tasks to skip.")
@click.option("--size", type=int, default=None, help="Maximum number of tasks to return.")
@click.option("--task-type", type=int, default=None, help="Filter by task type ID.")
@click.option("--tag", type=str, default=None, help="Filter tasks by tag.")
@click.option("--data-id", type=int, default=None, help="Filter tasks by dataset ID.")
@click.option("--data-name", type=str, default=None, help="Filter tasks by dataset name.")
@click.option("--status", type=str, default=None, help="Filter tasks by status.")
@click.option(
    "--format",
    "output_format",
    type=click.Choice(["compact", "table"]),
    default="compact",
    show_default=True,
    help="Output format.",
)
@click.option("--verbose", is_flag=True, help="Show detailed task information.")
def tasks_list(
    offset: int | None,
    size: int | None,
    task_type: int | None,
    tag: str | None,
    data_id: int | None,
    data_name: str | None,
    status: str | None,
    output_format: str,
    verbose: bool,
) -> None:
    """List tasks."""
    filters: dict[str, Any] = {}
    if tag:
        filters["tag"] = tag
    if data_id is not None:
        filters["data_id"] = data_id
    if data_name:
        filters["data_name"] = data_name
    if status:
        filters["status"] = status

    try:
        tasks_df = openml.tasks.list_tasks(
            offset=offset,
            limit=size,
            task_type=task_type,
            **filters,
        )
    except Exception as exc:  # noqa: BLE001
        raise click.ClickException(f"Error listing tasks: {exc}") from exc

    if tasks_df.empty:
        click.echo("No tasks found.")
        return

    if output_format == "table":
        _echo_table(tasks_df, "task")
    else:
        _echo_compact_tasks(tasks_df, verbose)


@tasks.command("info", help="Show details for a specific task.")
@click.argument("task_id")
def tasks_info(task_id: str) -> None:
    """Display detailed information about a task."""
    numeric_task_id = _validate_int(task_id, "task ID")
    try:
        task = openml.tasks.get_task(numeric_task_id)
    except Exception as exc:  # noqa: BLE001
        raise click.ClickException(f"Error retrieving task information: {exc}") from exc

    dataset = None
    try:
        dataset = task.get_dataset()
    except Exception:  # noqa: BLE001
        dataset = None

    metadata = [
        ("Task ID", getattr(task, "task_id", numeric_task_id)),
        ("Task Type", getattr(task, "task_type", getattr(task, "task_type_id", None))),
        ("Dataset ID", getattr(task, "dataset_id", getattr(dataset, "dataset_id", None))),
        ("Dataset", getattr(dataset, "name", None)),
        ("Target", getattr(task, "target_name", None)),
        ("Estimation", getattr(task, "estimation_procedure", None)),
    ]

    for label, field_value in metadata:
        if field_value:
            click.echo(f"{label:<10}: {field_value}")


@tasks.command("search", help="Search for tasks by name or dataset.")
@click.argument("query")
@click.option("--max-results", type=int, default=1000, show_default=True, help="Maximum results.")
@click.option("--tag", type=str, default=None, help="Filter tasks by tag before searching.")
@click.option("--verbose", is_flag=True, help="Show detailed task information.")
def tasks_search(query: str, max_results: int, tag: str | None, verbose: bool) -> None:
    """Search tasks."""
    try:
        tasks_df = openml.tasks.list_tasks(offset=0, limit=max_results, tag=tag)
    except Exception as exc:  # noqa: BLE001
        raise click.ClickException(f"Error searching tasks: {exc}") from exc

    if tasks_df.empty:
        click.echo("No tasks found.")
        return

    query_lower = query.lower()
    name_series = tasks_df.get("name", tasks_df.get("task_name", pd.Series(dtype=str)))
    name_series = name_series.astype(str).str.lower()
    dataset_series = tasks_df.get("data_name", pd.Series(dtype=str)).astype(str).str.lower()
    matching = tasks_df[
        name_series.str.contains(query_lower, na=False)
        | dataset_series.str.contains(query_lower, na=False)
        | tasks_df["task_id"].astype(str).str.contains(query_lower, na=False)
    ]

    if matching.empty:
        click.echo(f"No tasks found matching '{query}'.")
        return

    _echo_compact_tasks(matching, verbose)


if __name__ == "__main__":
    sys.exit(main())
