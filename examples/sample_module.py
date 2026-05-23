"""Sample module to demonstrate testpilot test generation."""


def add(a: int, b: int) -> int:
    """Return the sum of two integers."""
    return a + b


def divide(a: float, b: float) -> float:
    """Divide a by b. Raises ValueError on zero divisor."""
    if b == 0:
        raise ValueError("Cannot divide by zero")
    return a / b


def categorize(value: int) -> str:
    """Categorize an integer as negative, zero, or positive."""
    if value < 0:
        return "negative"
    if value == 0:
        return "zero"
    return "positive"


def fetch_user(user_id: int) -> dict:
    """Fetch a user from the database by ID. Returns empty dict if not found.

    (Simulated — always returns a stub for demo purposes.)
    """
    if not isinstance(user_id, int):
        raise TypeError("user_id must be an integer")
    if user_id <= 0:
        return {}
    return {"id": user_id, "name": f"User {user_id}"}


class Calculator:
    """A simple accumulator calculator."""

    def __init__(self, initial: float = 0.0) -> None:
        self._value = initial

    def add(self, amount: float) -> float:
        self._value += amount
        return self._value

    def subtract(self, amount: float) -> float:
        self._value -= amount
        return self._value

    def reset(self) -> None:
        self._value = 0.0

    @property
    def value(self) -> float:
        return self._value


class Stack:
    """A minimal LIFO stack."""

    def __init__(self) -> None:
        self._items: list = []

    def push(self, item) -> None:
        self._items.append(item)

    def pop(self):
        if not self._items:
            raise IndexError("pop from empty stack")
        return self._items.pop()

    def peek(self):
        if not self._items:
            return None
        return self._items[-1]

    def __len__(self) -> int:
        return len(self._items)
