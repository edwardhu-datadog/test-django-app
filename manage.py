#!/usr/bin/env python3
import os
import sys

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "hello_project.settings")
import telemetry  # noqa: F401 — must load after DJANGO_SETTINGS_MODULE is set


def main():
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
