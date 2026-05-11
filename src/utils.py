from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception
import requests
import gspread

# We retry on typical transient network exceptions
def is_transient_error(exception):
    # If it's an HTTP error, we don't retry on 4xx (client errors) unless it's 429 Too Many Requests
    if isinstance(exception, requests.exceptions.HTTPError):
        status_code = exception.response.status_code
        if status_code == 429 or status_code >= 500:
            return True
        return False
    # For gspread API errors
    if isinstance(exception, gspread.exceptions.APIError):
        try:
            status = exception.response.status_code
            if status == 429 or status >= 500:
                return True
        except AttributeError:
            pass
        return False
    # Retry on other connection/timeout errors
    if isinstance(exception, (requests.exceptions.ConnectionError, requests.exceptions.Timeout)):
        return True
    return False

# A generic retry decorator for network requests
network_retry = retry(
    retry=retry_if_exception(is_transient_error),
    stop=stop_after_attempt(5),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    reraise=True
)
