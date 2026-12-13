"""Custom exceptions and FastAPI exception handlers."""

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse


class NexoraException(Exception):
    """Base domain exception for NEXORA."""

    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        code: str = "nexora_error",
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.code = code
        super().__init__(message)


class NotFoundException(NexoraException):
    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__(message, status.HTTP_404_NOT_FOUND, "not_found")


class ForbiddenException(NexoraException):
    def __init__(self, message: str = "Insufficient permissions") -> None:
        super().__init__(message, status.HTTP_403_FORBIDDEN, "forbidden")


class UnauthorizedException(NexoraException):
    def __init__(self, message: str = "Authentication required") -> None:
        super().__init__(message, status.HTTP_401_UNAUTHORIZED, "unauthorized")


class ProviderNotConfiguredException(NexoraException):
    def __init__(self, message: str = "No AI provider is configured") -> None:
        super().__init__(
            message,
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "provider_not_configured",
        )


def register_exception_handlers(app: FastAPI) -> None:
    """Register global JSON exception handlers."""

    @app.exception_handler(NexoraException)
    async def nexora_exception_handler(
        _request: Request, exc: NexoraException
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message, "code": exc.code},
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(
        _request: Request, exc: HTTPException
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail, "code": "http_error"},
        )
