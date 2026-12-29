"""Typed errors. ValidationError subclasses ValueError so existing callers
catching the builtin keep working."""


class CheckerError(Exception):
    code = "checker_error"


class ValidationError(CheckerError, ValueError):
    code = "validation_error"


class NotFoundError(CheckerError, KeyError):
    code = "not_found"


class ConfigError(CheckerError, ValueError):
    code = "config_error"
