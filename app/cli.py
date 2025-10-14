"""Project command line entrypoint."""
from __future__ import annotations

import click

from app.db.cli import db as db_commands
from app.enrich.cli import enrich as enrich_commands
from app.ingest.cli import ingest as ingest_commands
from app.jobs.cli import jobs as jobs_commands  # noqa: F401
from app.reporting.cli import reporting as reporting_commands  # noqa: F401


@click.group()
def cli() -> None:
    """Root CLI group."""


# Register sub-commands
cli.add_command(db_commands)
cli.add_command(ingest_commands)
cli.add_command(enrich_commands)
cli.add_command(jobs_commands)
cli.add_command(reporting_commands)


if __name__ == '__main__':
    cli()
