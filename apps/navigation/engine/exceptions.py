"""Custom domain exceptions for the WAYSAATHI navigation engine."""


class NavigationError(Exception):
    """Base exception for navigation failures."""


class InvalidLocationError(NavigationError):
    """Raised when a start or destination location is missing, inactive, or invalid."""


class RouteNotFoundError(NavigationError):
    """Raised when no valid path exists between two locations in the graph."""


class NoAccessibleRouteError(RouteNotFoundError):
    """Raised when wheelchair accessibility constraints prevent reaching the destination."""


class EmergencyDepartmentNotConfiguredError(NavigationError):
    """Raised when a hospital has no active emergency department location configured."""
