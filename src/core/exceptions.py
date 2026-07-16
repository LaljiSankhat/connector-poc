from __future__ import annotations

from fastapi import status

from src.constants import SOMETHING_WENT_WRONG


class CustomException(Exception):
    message: str = SOMETHING_WENT_WRONG
    status_code: int = status.HTTP_400_BAD_REQUEST

    def __init__(self, message: str | None = None) -> None:
        if message:
            self.message = message
        super().__init__(self.message)


class BadRequestError(CustomException):
    status_code = status.HTTP_400_BAD_REQUEST


class UnauthorizedError(CustomException):
    status_code = status.HTTP_401_UNAUTHORIZED


class ForbiddenError(CustomException):
    status_code = status.HTTP_403_FORBIDDEN


class NotFoundError(CustomException):
    status_code = status.HTTP_404_NOT_FOUND


class AlreadyExistsError(CustomException):
    status_code = status.HTTP_409_CONFLICT


class UnprocessableEntityError(CustomException):
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY


class InvalidJWTTokenException(UnauthorizedError):
    message = "Invalid or expired token"
