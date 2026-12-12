from collections.abc import Callable
import threading
from types import TracebackType
from typing import Any, Self, TypeAlias
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from spg.context import ctx
from spg.logger import dev, log

JsonDict: TypeAlias = dict[str, Any]
JsonValue: TypeAlias = dict[str, Any] | list[Any] | str | int | float | bool | None
QueryParams: TypeAlias = dict[str, str | int | float | bool | None]
Headers: TypeAlias = dict[str, str]
ResponseCallback: TypeAlias = Callable[[JsonValue], Any]


class Request:
    """A lightweight HTTP client wrapper around `requests.Session`."""

    def __init__(
        self,
        server_address: str,
        default_timeout: float = 10.0,
        max_retries: int = 3,
        backoff_factor: float = 0.5,
    ) -> None:
        self.server_address: str = server_address.rstrip("/")
        self.default_timeout: float = default_timeout
        self.session: requests.Session = self._create_session(
            max_retries=max_retries,
            backoff_factor=backoff_factor,
        )

    @staticmethod
    def _create_session(max_retries: int, backoff_factor: float) -> requests.Session:
        session = requests.Session()
        retry_strategy = Retry(
            total=max_retries,
            backoff_factor=backoff_factor,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "PUT", "DELETE", "OPTIONS", "TRACE", "POST"],
            raise_on_status=False,
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        return session

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        self.close()

    def close(self) -> None:
        self.session.close()

    def _build_url(self, end_point: str) -> str:
        clean_endpoint: str = end_point.lstrip("/")
        return f"{self.server_address}/{clean_endpoint}"

    def _send(
        self,
        method: str,
        end_point: str,
        payload: JsonDict | list[Any] | None = None,
        params: QueryParams | None = None,
        headers: Headers | None = None,
        time_out: float | None = None,
    ) -> JsonValue:
        url: str = self._build_url(end_point)
        timeout: float = time_out if time_out is not None else self.default_timeout

        dev.debug(f"{method} {url} | params={params} | payload={payload}")

        try:
            response: requests.Response = self.session.request(
                method=method,
                url=url,
                json=payload,
                params=params,
                headers=headers,
                timeout=timeout,
            )
            response.raise_for_status()
            dev.debug(f"{method} {url} -> {response.status_code}")

            if response.content:
                try:
                    return response.json()
                except ValueError:
                    return response.text
            return None

        except requests.exceptions.HTTPError as err:
            dev.error(f"HTTP Error on {method} {url}: {err}")
        except requests.exceptions.Timeout:
            dev.error(f"Timeout on {method} {url} after {timeout}s")
        except requests.exceptions.ConnectionError:
            dev.error(f"Connection Error: Could not connect to {url}")
        except requests.exceptions.RequestException as err:
            dev.error(f"Request Error on {method} {url}: {err}")

        return None

    def _send_async(
        self,
        method: str,
        end_point: str,
        on_done: ResponseCallback | None = None,
        payload: JsonDict | list[Any] | None = None,
        params: QueryParams | None = None,
        headers: Headers | None = None,
        time_out: float | None = None,
    ) -> threading.Thread:
        """Runs `_send` in a background daemon thread and dispatches `on_done` on the UI thread."""

        def _worker() -> None:
            result = self._send(
                method,
                end_point,
                payload=payload,
                params=params,
                headers=headers,
                time_out=time_out,
            )
            if on_done is not None:
                cb: ResponseCallback = on_done
                if ctx.has_app:
                    ctx.app.wait(0.0, lambda res=result, fn=cb: fn(res))
                else:
                    cb(result)

        thread = threading.Thread(
            target=_worker,
            name=f"spg-req-{method.lower()}",
            daemon=True,
        )
        thread.start()
        return thread

    # --- synchronous methods ---------------------------------------------

    def get(
        self,
        end_point: str,
        params: QueryParams | None = None,
        headers: Headers | None = None,
        time_out: float | None = None,
    ) -> JsonValue:
        return self._send(
            "GET", end_point, params=params, headers=headers, time_out=time_out
        )

    def post(
        self,
        end_point: str,
        payload: JsonDict | list[Any] | None = None,
        headers: Headers | None = None,
        time_out: float | None = None,
    ) -> JsonValue:
        return self._send(
            "POST", end_point, payload=payload, headers=headers, time_out=time_out
        )

    def put(
        self,
        end_point: str,
        payload: JsonDict | list[Any] | None = None,
        headers: Headers | None = None,
        time_out: float | None = None,
    ) -> JsonValue:
        return self._send(
            "PUT", end_point, payload=payload, headers=headers, time_out=time_out
        )

    def delete(
        self,
        end_point: str,
        params: QueryParams | None = None,
        headers: Headers | None = None,
        time_out: float | None = None,
    ) -> JsonValue:
        return self._send(
            "DELETE",
            end_point,
            params=params,
            headers=headers,
            time_out=time_out,
        )

    # --- asynchronous (non-blocking) methods -----------------------------

    def get_async(
        self,
        end_point: str,
        on_done: ResponseCallback | None = None,
        params: QueryParams | None = None,
        headers: Headers | None = None,
        time_out: float | None = None,
    ) -> threading.Thread:
        """Non-blocking HTTP GET; calls `on_done(response)` safely on the UI thread."""
        return self._send_async(
            "GET",
            end_point,
            on_done=on_done,
            params=params,
            headers=headers,
            time_out=time_out,
        )

    def post_async(
        self,
        end_point: str,
        payload: JsonDict | list[Any] | None = None,
        on_done: ResponseCallback | None = None,
        headers: Headers | None = None,
        time_out: float | None = None,
    ) -> threading.Thread:
        """Non-blocking HTTP POST; calls `on_done(response)` safely on the UI thread."""
        return self._send_async(
            "POST",
            end_point,
            on_done=on_done,
            payload=payload,
            headers=headers,
            time_out=time_out,
        )

    def put_async(
        self,
        end_point: str,
        payload: JsonDict | list[Any] | None = None,
        on_done: ResponseCallback | None = None,
        headers: Headers | None = None,
        time_out: float | None = None,
    ) -> threading.Thread:
        """Non-blocking HTTP PUT; calls `on_done(response)` safely on the UI thread."""
        return self._send_async(
            "PUT",
            end_point,
            on_done=on_done,
            payload=payload,
            headers=headers,
            time_out=time_out,
        )

    def delete_async(
        self,
        end_point: str,
        on_done: ResponseCallback | None = None,
        params: QueryParams | None = None,
        headers: Headers | None = None,
        time_out: float | None = None,
    ) -> threading.Thread:
        """Non-blocking HTTP DELETE; calls `on_done(response)` safely on the UI thread."""
        return self._send_async(
            "DELETE",
            end_point,
            on_done=on_done,
            params=params,
            headers=headers,
            time_out=time_out,
        )


class Server:
    """A lightweight FastAPI server wrapper designed for SPG applications.

    Wraps `FastAPI` and `uvicorn` with clean route decorators, optional CORS
    support, background thread execution (so the Pygame UI loop never blocks),
    and a thread-safe helper to dispatch UI updates onto the main SPG loop.

    Attributes:
        title: Human-readable title shown in OpenAPI docs.
        host: Network interface address to bind to (e.g., "127.0.0.1" or "0.0.0.0").
        port: TCP port number to listen on.
        app: The underlying `FastAPI` application instance.
    """

    def __init__(
        self,
        title: str = "SPG Server",
        host: str = "127.0.0.1",
        port: int = 8000,
        enable_cors: bool = True,
    ) -> None:
        """Initializes the FastAPI server wrapper.

        Args:
            title: Title displayed in FastAPI's automatic `/docs` page.
            host: Bind address (default "127.0.0.1").
            port: Port number to listen on (default 8000).
            enable_cors: Whether to allow cross-origin requests by default.
        """
        self.title: str = title
        self.host: str = host
        self.port: int = port
        self.app: FastAPI = FastAPI(title=title)

        self._uvicorn_server: uvicorn.Server | None = None
        self._thread: threading.Thread | None = None

        if enable_cors:
            self.app.add_middleware(
                CORSMiddleware,
                allow_origins=["*"],
                allow_credentials=True,
                allow_methods=["*"],
                allow_headers=["*"],
            )

    @property
    def url(self) -> str:
        """Returns the base HTTP URL for this server (e.g., 'http://127.0.0.1:8000')."""
        return f"http://{self.host}:{self.port}"

    @property
    def running(self) -> bool:
        """Returns True if the background server thread is currently alive."""
        return self._thread is not None and self._thread.is_alive()

    # --- route decorators ------------------------------------------------

    def get(self, path: str, **kwargs: Any) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        """Registers an HTTP GET endpoint."""
        return self.app.get(path, **kwargs)

    def post(self, path: str, **kwargs: Any) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        """Registers an HTTP POST endpoint."""
        return self.app.post(path, **kwargs)

    def put(self, path: str, **kwargs: Any) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        """Registers an HTTP PUT endpoint."""
        return self.app.put(path, **kwargs)

    def delete(self, path: str, **kwargs: Any) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        """Registers an HTTP DELETE endpoint."""
        return self.app.delete(path, **kwargs)

    # --- UI thread bridge ------------------------------------------------

    @staticmethod
    def on_ui_thread(fn: Callable[[], Any]) -> None:
        """Schedules a callback to run safely on the main SPG UI thread."""
        if ctx.has_app:
            ctx.app.wait(0.0, fn)
        else:
            fn()

    # --- lifecycle -------------------------------------------------------

    def start(self, background: bool = True, log_level: str = "warning") -> Self:
        """Starts the FastAPI server either in a background thread or blocking.

        Args:
            background: If True (default), runs Uvicorn in a daemon thread so
                `App.run()` is not blocked. If False, blocks the current thread.
            log_level: Uvicorn log level ("critical", "error", "warning", "info").

        Returns:
            Self for method chaining.
        """
        if self.running:
            dev.warn("Server %r is already running on %s", self.title, self.url)
            return self

        config = uvicorn.Config(
            self.app,
            host=self.host,
            port=self.port,
            log_level=log_level,
        )
        self._uvicorn_server = uvicorn.Server(config)

        if background:
            self._thread = threading.Thread(
                target=self._uvicorn_server.run,
                name=f"spg-server-{self.port}",
                daemon=True,
            )
            self._thread.start()
            log.info("Server %r listening on %s (background)", self.title, self.url)
        else:
            log.info("Server %r listening on %s (blocking)", self.title, self.url)
            self._uvicorn_server.run()

        return self

    def stop(self) -> None:
        """Signals the background Uvicorn server to shut down gracefully."""
        if self._uvicorn_server is not None:
            self._uvicorn_server.should_exit = True
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        self._uvicorn_server = None
        self._thread = None
        log.info("Server %r stopped", self.title)

    def __enter__(self) -> Self:
        """Starts the server in the background when entering a context block."""
        return self.start(background=True)

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Stops the server cleanly when exiting a context block."""
        self.stop()