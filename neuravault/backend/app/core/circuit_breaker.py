"""
Circuit breaker pattern for external API calls.

Prevents cascading failures when external services (Gemini, OpenAI) are down.
"""
from enum import Enum
from datetime import datetime, timedelta
from typing import Callable, Any, Optional
import asyncio
import logging

logger = logging.getLogger(__name__)


class CircuitState(Enum):
    """Circuit breaker states."""
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing if service recovered


class CircuitBreaker:
    """
    Circuit breaker for external API calls.

    States:
    - CLOSED: Normal operation, requests pass through
    - OPEN: Too many failures, reject requests immediately
    - HALF_OPEN: After timeout, allow test requests

    Thresholds:
    - failure_threshold: Number of failures before opening circuit
    - timeout: Time to wait before trying again (half-open)
    - success_threshold: Successes needed in half-open to close circuit
    """

    def __init__(
        self,
        name: str,
        failure_threshold: int = 5,
        timeout_seconds: int = 60,
        success_threshold: int = 2,
    ):
        self.name = name
        self.failure_threshold = failure_threshold
        self.timeout = timedelta(seconds=timeout_seconds)
        self.success_threshold = success_threshold

        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time: Optional[datetime] = None
        self.last_state_change = datetime.now()

    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to try half-open state."""
        if self.state == CircuitState.OPEN and self.last_failure_time:
            return datetime.now() - self.last_failure_time >= self.timeout
        return False

    def _record_success(self):
        """Record successful call."""
        if self.state == CircuitState.HALF_OPEN:
            self.success_count += 1
            if self.success_count >= self.success_threshold:
                self._close_circuit()
        elif self.state == CircuitState.CLOSED:
            # Reset failure count on success
            self.failure_count = 0

    def _record_failure(self):
        """Record failed call."""
        self.failure_count += 1
        self.last_failure_time = datetime.now()

        if self.state == CircuitState.HALF_OPEN:
            # Failed during test, reopen circuit
            self._open_circuit()
        elif self.state == CircuitState.CLOSED:
            if self.failure_count >= self.failure_threshold:
                self._open_circuit()

    def _open_circuit(self):
        """Open the circuit (reject requests)."""
        self.state = CircuitState.OPEN
        self.last_state_change = datetime.now()
        self.success_count = 0
        logger.warning(
            f"circuit_breaker name={self.name} state=OPEN "
            f"failures={self.failure_count}"
        )

    def _close_circuit(self):
        """Close the circuit (normal operation)."""
        self.state = CircuitState.CLOSED
        self.last_state_change = datetime.now()
        self.failure_count = 0
        self.success_count = 0
        logger.info(
            f"circuit_breaker name={self.name} state=CLOSED "
            f"recovered=true"
        )

    def _half_open_circuit(self):
        """Half-open the circuit (testing)."""
        self.state = CircuitState.HALF_OPEN
        self.last_state_change = datetime.now()
        self.success_count = 0
        logger.info(
            f"circuit_breaker name={self.name} state=HALF_OPEN "
            f"testing=true"
        )

    def call_sync(self, func: Callable, *args, **kwargs) -> Any:
        """
        Execute a synchronous function with circuit breaker protection.
        """
        if self._should_attempt_reset():
            self._half_open_circuit()

        if self.state == CircuitState.OPEN:
            raise CircuitBreakerOpenError(
                f"Circuit breaker '{self.name}' is OPEN. "
                f"Service unavailable, try again later."
            )

        try:
            result = func(*args, **kwargs)
            self._record_success()
            return result
        except Exception as e:
            self._record_failure()
            logger.error(
                f"circuit_breaker name={self.name} state={self.state.value} "
                f"error={type(e).__name__} message={str(e)}"
            )
            raise

    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """
        Execute function with circuit breaker protection.

        Args:
            func: Async function to call
            *args, **kwargs: Arguments to pass to function

        Returns:
            Function result

        Raises:
            CircuitBreakerOpenError: If circuit is open
            Original exception: If function fails
        """
        # Check if we should attempt reset
        if self._should_attempt_reset():
            self._half_open_circuit()

        # Reject if circuit is open
        if self.state == CircuitState.OPEN:
            raise CircuitBreakerOpenError(
                f"Circuit breaker '{self.name}' is OPEN. "
                f"Service unavailable, try again later."
            )

        # Attempt call
        try:
            if asyncio.iscoroutinefunction(func):
                result = await func(*args, **kwargs)
            else:
                result = func(*args, **kwargs)

            self._record_success()
            return result

        except Exception as e:
            self._record_failure()
            logger.error(
                f"circuit_breaker name={self.name} state={self.state.value} "
                f"error={type(e).__name__} message={str(e)}"
            )
            raise

    def get_state(self) -> dict:
        """Get current circuit breaker state."""
        return {
            "name": self.name,
            "state": self.state.value,
            "failure_count": self.failure_count,
            "success_count": self.success_count,
            "last_failure": self.last_failure_time.isoformat() if self.last_failure_time else None,
            "last_state_change": self.last_state_change.isoformat(),
        }


class CircuitBreakerOpenError(Exception):
    """Raised when circuit breaker is open."""
    pass


# Global circuit breakers for external services
gemini_embedding_breaker = CircuitBreaker(
    name="gemini_embedding",
    failure_threshold=5,
    timeout_seconds=60,
    success_threshold=2,
)

gemini_llm_breaker = CircuitBreaker(
    name="gemini_llm",
    failure_threshold=5,
    timeout_seconds=60,
    success_threshold=2,
)

openai_breaker = CircuitBreaker(
    name="openai",
    failure_threshold=5,
    timeout_seconds=60,
    success_threshold=2,
)
