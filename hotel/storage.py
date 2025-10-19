"""Utilities for persisting the hotel data to JSON."""
from __future__ import annotations

import json
from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import Dict, Iterable, List

from .models import (
    Accommodation,
    AccommodationType,
    Client,
    Comanda,
    ComandaItem,
    Product,
    Reservation,
    ReservationStatus,
    parse_date,
)


class Storage:
    """Simple JSON-backed storage for the hotel entities."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._data = {
            "clients": {},
            "accommodation_types": {},
            "accommodations": {},
            "products": {},
            "reservations": {},
            "comandas": {},
        }
        self.load()

    # ------------------------------------------------------------------
    # Serialization helpers
    # ------------------------------------------------------------------
    def _serialize_date(self, value: date) -> str:
        return value.isoformat()

    def _serialize_comanda(self, comanda: Comanda) -> Dict:
        data = asdict(comanda)
        data["items"] = [asdict(item) for item in comanda.items]
        return data

    def _serialize_reservation(self, reservation: Reservation) -> Dict:
        data = asdict(reservation)
        data["check_in"] = self._serialize_date(reservation.check_in)
        data["check_out"] = self._serialize_date(reservation.check_out)
        data["status"] = reservation.status.value
        return data

    def _serialize(self) -> Dict:
        return {
            "clients": {k: asdict(v) for k, v in self.clients.items()},
            "accommodation_types": {k: asdict(v) for k, v in self.accommodation_types.items()},
            "accommodations": {k: asdict(v) for k, v in self.accommodations.items()},
            "products": {k: asdict(v) for k, v in self.products.items()},
            "reservations": {k: self._serialize_reservation(v) for k, v in self.reservations.items()},
            "comandas": {k: self._serialize_comanda(v) for k, v in self.comandas.items()},
        }

    # ------------------------------------------------------------------
    # Deserialization helpers
    # ------------------------------------------------------------------
    def _load_clients(self, clients: Dict[str, Dict]) -> Dict[str, Client]:
        return {k: Client(**v) for k, v in clients.items()}

    def _load_accommodation_types(self, types: Dict[str, Dict]) -> Dict[str, AccommodationType]:
        return {k: AccommodationType(**v) for k, v in types.items()}

    def _load_accommodations(self, accommodations: Dict[str, Dict]) -> Dict[str, Accommodation]:
        return {k: Accommodation(**v) for k, v in accommodations.items()}

    def _load_products(self, products: Dict[str, Dict]) -> Dict[str, Product]:
        return {k: Product(**v) for k, v in products.items()}

    def _load_reservations(self, reservations: Dict[str, Dict]) -> Dict[str, Reservation]:
        loaded: Dict[str, Reservation] = {}
        for key, value in reservations.items():
            value = value.copy()
            value["check_in"] = parse_date(value["check_in"])
            value["check_out"] = parse_date(value["check_out"])
            value["status"] = ReservationStatus(value["status"])
            loaded[key] = Reservation(**value)
        return loaded

    def _load_comandas(self, comandas: Dict[str, Dict]) -> Dict[str, Comanda]:
        loaded: Dict[str, Comanda] = {}
        for key, value in comandas.items():
            items = [ComandaItem(**item) for item in value.get("items", [])]
            loaded[key] = Comanda(comanda_id=value["comanda_id"], reservation_id=value["reservation_id"], items=items)
        return loaded

    # ------------------------------------------------------------------
    def load(self) -> None:
        if not self.path.exists():
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.save()
            return

        with self.path.open("r", encoding="utf-8") as fh:
            raw = json.load(fh)

        self.clients = self._load_clients(raw.get("clients", {}))
        self.accommodation_types = self._load_accommodation_types(raw.get("accommodation_types", {}))
        self.accommodations = self._load_accommodations(raw.get("accommodations", {}))
        self.products = self._load_products(raw.get("products", {}))
        self.reservations = self._load_reservations(raw.get("reservations", {}))
        self.comandas = self._load_comandas(raw.get("comandas", {}))

    def save(self) -> None:
        serialized = self._serialize()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8") as fh:
            json.dump(serialized, fh, indent=2, ensure_ascii=False)

    # ------------------------------------------------------------------
    # Helpers for iterating across data
    # ------------------------------------------------------------------
    def list_clients(self) -> Iterable[Client]:
        return self.clients.values()

    def list_accommodation_types(self) -> Iterable[AccommodationType]:
        return self.accommodation_types.values()

    def list_accommodations(self) -> Iterable[Accommodation]:
        return self.accommodations.values()

    def list_products(self) -> Iterable[Product]:
        return self.products.values()

    def list_reservations(self) -> Iterable[Reservation]:
        return self.reservations.values()

    def list_comandas(self) -> Iterable[Comanda]:
        return self.comandas.values()
