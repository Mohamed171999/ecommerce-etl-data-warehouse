"""Call an API and try again when the problem may be temporary."""

import time

import requests

ATTEMPTS = 3


class CallError(RuntimeError):
    def __init__(self, problem, status=None):
        super().__init__(problem)
        self.status = status


def call(method, url, read=requests.Response.json, **options):
    """Return the answer (JSON unless another reader is given), or raise CallError."""
    for attempt in range(1, ATTEMPTS + 1):
        status = None
        try:
            response = requests.request(method, url, timeout=30, **options)
        except requests.RequestException as error:
            problem = f"no answer ({type(error).__name__})"
        else:
            status = response.status_code
            if status == 200:
                return read(response)
            problem = f"{status}: {response.text.strip()}"
            if status < 500 and status != 429:
                break  # a wrong token or a wrong date will not fix itself
        print(f"  attempt {attempt} failed, {problem}")
        if attempt < ATTEMPTS:
            time.sleep(attempt)
    raise CallError(problem, status)
