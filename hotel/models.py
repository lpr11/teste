"""Domain models for the hotel management system."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum
from typing import Dict, List, Optional


class ReservationStatus(str, Enum):
    """Enumeration of reservation status values."""

    PENDING = "pending"
    CONFIRMED = "confirmed"
    CHECKED_IN = "checked_in"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


@dataclass
class Client:
    """Represents a guest or customer of the hotel."""

    client_id: str
    name: str
    email: str
    phone: str
    document: str


@dataclass
class AccommodationType:
    """The type of an accommodation such as chalet or apartment."""

    type_id: str
    name: str
    description: str


@dataclass
class Accommodation:
    """Represents an individual accommodation unit."""

    accommodation_id: str
    name: str
    type_id: str
    capacity_adults: int
    capacity_children: int
    allows_pets: bool
    base_price: float


@dataclass
class Product:
    """Products available for purchase in a comanda."""

    product_id: str
    name: str
    price: float


@dataclass
class ComandaItem:
    """An item ordered by the guest during their stay."""

    product_id: str
    quantity: int


@dataclass
class Comanda:
    """Comanda associated with a reservation."""

    comanda_id: str
    reservation_id: str
    items: List[ComandaItem] = field(default_factory=list)

    def total_value(self, products: Dict[str, Product]) -> float:
        total = 0.0
        for item in self.items:
            product = products.get(item.product_id)
            if product:
                total += product.price * item.quantity
        return total


@dataclass
class Reservation:
    """A reservation for an accommodation."""

    reservation_id: str
    client_id: str
    accommodation_id: str
    check_in: date
    check_out: date
    adults: int
    children: int
    pets: int
    status: ReservationStatus = ReservationStatus.PENDING
    total_value: float = 0.0
    paid_value: float = 0.0
    comanda_id: Optional[str] = None

    def nights(self) -> int:
        return (self.check_out - self.check_in).days

    def balance(self) -> float:
        return max(0.0, self.total_value - self.paid_value)

    def register_payment(self, amount: float) -> None:
        self.paid_value += amount
        if self.paid_value >= self.total_value and self.status == ReservationStatus.CHECKED_IN:
            self.status = ReservationStatus.COMPLETED


def parse_date(value: str) -> date:
    """Parse a string into a :class:`~datetime.date`."""

    return datetime.strptime(value, "%Y-%m-%d").date()
