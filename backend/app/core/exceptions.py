from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class RuleWeaveError(Exception):
    def __init__(self, message: str, status_code: int = 400, code: str = "RULEWEAVE_ERROR"):
        self.message = message
        self.status_code = status_code
        self.code = code
        super().__init__(message)


class NotFoundError(RuleWeaveError):
    def __init__(self, resource: str):
        super().__init__(f"{resource} not found", status_code=404, code="NOT_FOUND")


class ForbiddenError(RuleWeaveError):
    def __init__(self, message: str = "Insufficient permissions"):
        super().__init__(message, status_code=403, code="FORBIDDEN")


class ProviderNotConfiguredError(RuleWeaveError):
    def __init__(self, provider: str):
        super().__init__(
            f"{provider} is not configured. Set the required environment variables to enable this feature.",
            status_code=503,
            code="PROVIDER_NOT_CONFIGURED",
        )


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(RuleWeaveError)
    async def handle_ruleweave_error(_: Request, exc: RuleWeaveError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.message}},
        )
