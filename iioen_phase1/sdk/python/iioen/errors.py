class IIOENError(Exception):
    """Base error for the IIOEN SDK."""


class IIOENConfigError(IIOENError):
    """Raised when required SDK configuration is missing."""


class IIOENAPIError(IIOENError):
    """Raised when the IIOEN API returns a failed response."""

    def __init__(self, status_code: int, message: str, response_text: str = ""):
        self.status_code = status_code
        self.message = message
        self.response_text = response_text
        super().__init__(f"IIOEN API error {status_code}: {message}")
