"""Custom exceptions so the CLI can show friendly errors instead of tracebacks."""


class TrackerError(Exception):
    """Base class for all expected, user-facing errors."""


class ValidationError(TrackerError):
    """Bad input (empty name, invalid date, duplicate entry...)."""


class NotFoundError(TrackerError):
    """A user, project or task could not be found."""


class StorageError(TrackerError):
    """The data file could not be read or written."""
