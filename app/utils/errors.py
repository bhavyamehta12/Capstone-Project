"""Typed errors with messages safe for clients."""


class Problem(Exception):
    status = 422

    def __init__(self, message, status=None):
        super().__init__(message)
        if status:
            self.status = status


class InvalidAssetError(Problem):
    pass


class InvalidTicketError(Problem):
    pass


class InvalidStatusTransitionError(Problem):
    status = 409


class SLAConfigurationError(Problem):
    status = 503


class FileProcessingError(Problem):
    pass


class DatabaseConnectionError(Problem):
    status = 503


def require(test, message="Access denied", status=403):
    if not test:
        raise Problem(message, status)
