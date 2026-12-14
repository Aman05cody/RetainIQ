from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from starlette.exceptions import HTTPException


class ApiError(Exception):
    def __init__(self, status, code, message, headers=None):
        self.status, self.code, self.message, self.headers = (
            status,
            code,
            message,
            headers,
        )
        super().__init__(code)


class FieldError(BaseModel):
    location: list[str | int]
    code: str


class ErrorDetail(BaseModel):
    code: str
    message: str
    request_id: str
    fields: list[FieldError] | None = None


class ErrorResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "error": {
                        "code": "validation_error",
                        "message": "Check the request fields.",
                        "request_id": "illustrative-request-id",
                        "fields": [
                            {"location": ["body", "features"], "code": "missing"}
                        ],
                    },
                }
            ]
        }
    )
    error: ErrorDetail


def error_response(
    request: Request,
    status: int,
    code: str,
    message: str,
    *,
    fields: list[FieldError] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    body = ErrorResponse(
        error=ErrorDetail(
            code=code,
            message=message,
            request_id=request.state.request_id,
            fields=fields,
        )
    )
    return JSONResponse(
        body.model_dump(exclude_none=True), status_code=status, headers=headers
    )


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def handle_api(request: Request, exc: ApiError) -> JSONResponse:
        return error_response(
            request, exc.status, exc.code, exc.message, headers=exc.headers
        )

    @app.exception_handler(HTTPException)
    async def handle_http(request: Request, exc: HTTPException) -> JSONResponse:
        messages = {
            401: ("unauthorized", "Authentication is required."),
            403: ("forbidden", "Access is forbidden."),
            404: ("not_found", "The requested resource was not found."),
            405: ("method_not_allowed", "The request method is not allowed."),
        }
        code, message = messages.get(
            exc.status_code, ("http_error", "The request failed.")
        )
        return error_response(
            request, exc.status_code, code, message, headers=exc.headers
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        fields = [
            FieldError(location=list(issue["loc"]), code=issue["type"])
            for issue in exc.errors()
        ]
        return error_response(
            request, 422, "validation_error", "Check the request fields.", fields=fields
        )
