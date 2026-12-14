# Lecture 02 · Python Environments, Git and Repository Structure

## Prerequisites

Know how to open a terminal and change directories.

## Learning objectives

- Explain the relationship between the interpreter and environment.
- Explain why a lockfile matters.
- Locate code, documentation, migrations and approved artifacts.

## Concepts and terminology

Python imports modules from the active interpreter's package environment and import path. An isolated environment makes a particular version of an analysis library available to one project without changing another. A manifest declares requirements and a lockfile resolves a reproducible dependency set.

Git separates working files, the index and commits. Generated reports, local credentials and transient cache files belong outside the review set. Repository folders describe responsibilities rather than phases. Backend code is under backend, ML workflows under ml, the product UI under frontend, and schema changes under supabase.

## Formula or engineering rule

Same code + same input checksum + same lockfile and interpreter + same settings gives a reproducible starting point. Native BLAS versions and CPU scheduling can still affect timing.

## Worked example

If one collaborator has NumPy 1.x globally and RetainIQ uses a locked NumPy 2.x environment, an unqualified system Python may import the wrong version. Run the same version query through the managed environment on both machines. Compare path, interpreter version and package version before debugging the algorithm.

## Read the RetainIQ implementation

Open [backend/pyproject.toml](../../../backend/pyproject.toml#L1), lines 1–11. This excerpt is from the repository and may rely on surrounding definitions. Read the linked implementation before copying it.

```text
[project]
name = "retainiq-api"
version = "0.1.0"
description = "RetainIQ API and domain services"
requires-python = ">=3.11,<3.12"
dependencies = [
    "fastapi==0.168.0",
    "psycopg-pool==3.2.8",
    "psycopg[binary]==3.2.13",
    "pydantic-settings==2.16.4",
    "pyjwt[crypto]==2.15.0",
```

1. Project metadata includes the supported Python version range.
2. FastAPI and Pydantic provide the request contract.
3. Psycopg manages connection and query interaction with PostgreSQL.
4. PyJWT and its crypto support verify provider signatures. 

The companion guide explains the adjacent workflow and its assumptions. [docs/SETUP_GUIDE.md](../../../docs/SETUP_GUIDE.md)

## Workflow

```mermaid
flowchart LR
    N0["Manifest"] --> N1
    N1["Lock resolution"] --> N2
    N2["Isolated environment"] --> N3
    N3["Reproducible command"]
```

## Common mistakes

- Running the system interpreter instead of the locked environment.
- Committing environment files.
- Treating a modern Git status with no commits as a completed history audit.

## Debugging

Print sys.executable and importlib.metadata.version for the failing dependency. Compare the working directory and PYTHONPATH for commands that import backend and ML modules together.

## Practice

Use uv sync for the backend, find its Python version, and explain why a copied virtual environment might fail on Windows.

### Solution and how to verify it

Use uv sync --project backend --locked --group data, then uv run --project backend python --version. Recreate the environment on Windows because resolved packages and executable links can depend on the OS and Python build.

## Interview questions

**What is the difference between a dependency manifest and lockfile?**

The manifest states constraints and the lockfile resolves a concrete reproducible set.

**What should be versioned?**

Version code, migrations, documentation and authorized provenance. Credentials and private datasets stay outside source control.

## Quick revision

Check the interpreter, package resolver, current directory and lockfile before debugging code.
