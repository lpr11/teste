"""High level services implementing the hotel workflows."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date
from typing import Dict, List, Optional, Tuple
from uuid import uuid4

from .models import (
    Accommodation,
    AccommodationType,
    Client,
    Comanda,
    ComandaItem,
    Product,
    Reservation,
    ReservationStatus,
)
from .storage import Storage

# Pricing configuration for the reservation total calculation.
ADULT_SURCHARGE = 50.0
CHILD_SURCHARGE = 25.0
PET_SURCHARGE = 40.0


class HotelService:
    """Service facade exposing the business operations."""

    def __init__(self, storage: Storage) -> None:
        self.storage = storage

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _generate_id(self, prefix: str) -> str:
        return f"{prefix}_{uuid4().hex[:8]}"

    def _get_reservation(self, reservation_id: str) -> Reservation:
        try:
            return self.storage.reservations[reservation_id]
        except KeyError as exc:
            raise ValueError(f"Reserva '{reservation_id}' não encontrada.") from exc

    def _reservation_overlaps(self, reservation: Reservation, check_in: date, check_out: date) -> bool:
        latest_start = max(reservation.check_in, check_in)
        earliest_end = min(reservation.check_out, check_out)
        return latest_start < earliest_end

    def _validate_availability(self, accommodation_id: str, check_in: date, check_out: date, ignore_reservation: Optional[str] = None) -> None:
        for reservation in self.storage.list_reservations():
            if reservation.accommodation_id != accommodation_id:
                continue
            if ignore_reservation and reservation.reservation_id == ignore_reservation:
                continue
            if reservation.status == ReservationStatus.CANCELLED:
                continue
            if self._reservation_overlaps(reservation, check_in, check_out):
                raise ValueError("Acomodação indisponível no período informado.")

    def _calculate_total_value(self, accommodation: Accommodation, nights: int, adults: int, children: int, pets: int) -> float:
        base_value = nights * accommodation.base_price
        return base_value + adults * ADULT_SURCHARGE + children * CHILD_SURCHARGE + pets * PET_SURCHARGE

    # ------------------------------------------------------------------
    # CRUD operations
    # ------------------------------------------------------------------
    def register_client(self, name: str, email: str, phone: str, document: str) -> Client:
        client_id = self._generate_id("cli")
        client = Client(client_id=client_id, name=name, email=email, phone=phone, document=document)
        self.storage.clients[client_id] = client
        self.storage.save()
        return client

    def register_accommodation_type(self, name: str, description: str) -> AccommodationType:
        type_id = self._generate_id("type")
        accommodation_type = AccommodationType(type_id=type_id, name=name, description=description)
        self.storage.accommodation_types[type_id] = accommodation_type
        self.storage.save()
        return accommodation_type

    def register_accommodation(
        self,
        name: str,
        type_id: str,
        capacity_adults: int,
        capacity_children: int,
        allows_pets: bool,
        base_price: float,
    ) -> Accommodation:
        if type_id not in self.storage.accommodation_types:
            raise ValueError("Tipo de acomodação inválido.")
        accommodation_id = self._generate_id("aco")
        accommodation = Accommodation(
            accommodation_id=accommodation_id,
            name=name,
            type_id=type_id,
            capacity_adults=capacity_adults,
            capacity_children=capacity_children,
            allows_pets=allows_pets,
            base_price=base_price,
        )
        self.storage.accommodations[accommodation_id] = accommodation
        self.storage.save()
        return accommodation

    def register_product(self, name: str, price: float) -> Product:
        product_id = self._generate_id("prd")
        product = Product(product_id=product_id, name=name, price=price)
        self.storage.products[product_id] = product
        self.storage.save()
        return product

    # ------------------------------------------------------------------
    # Reservation lifecycle
    # ------------------------------------------------------------------
    def create_reservation(
        self,
        client_id: str,
        accommodation_id: str,
        check_in: date,
        check_out: date,
        adults: int,
        children: int,
        pets: int,
    ) -> Reservation:
        if client_id not in self.storage.clients:
            raise ValueError("Cliente inválido.")
        try:
            accommodation = self.storage.accommodations[accommodation_id]
        except KeyError as exc:
            raise ValueError("Acomodação inválida.") from exc

        if adults > accommodation.capacity_adults or children > accommodation.capacity_children:
            raise ValueError("Capacidade da acomodação excedida.")
        if pets and not accommodation.allows_pets:
            raise ValueError("Acomodação não permite pets.")
        if check_in >= check_out:
            raise ValueError("Datas de check-in e check-out inválidas.")

        self._validate_availability(accommodation_id, check_in, check_out)

        reservation_id = self._generate_id("res")
        reservation = Reservation(
            reservation_id=reservation_id,
            client_id=client_id,
            accommodation_id=accommodation_id,
            check_in=check_in,
            check_out=check_out,
            adults=adults,
            children=children,
            pets=pets,
            status=ReservationStatus.PENDING,
        )
        reservation.total_value = self._calculate_total_value(
            accommodation=accommodation,
            nights=reservation.nights(),
            adults=adults,
            children=children,
            pets=pets,
        )
        self.storage.reservations[reservation_id] = reservation
        self.storage.save()
        return reservation

    def confirm_reservation(self, reservation_id: str) -> Reservation:
        reservation = self._get_reservation(reservation_id)
        if reservation.status not in {ReservationStatus.PENDING, ReservationStatus.CONFIRMED}:
            raise ValueError("Reserva não pode ser confirmada no status atual.")
        reservation.status = ReservationStatus.CONFIRMED
        self.storage.save()
        return reservation

    def cancel_reservation(self, reservation_id: str) -> Reservation:
        reservation = self._get_reservation(reservation_id)
        reservation.status = ReservationStatus.CANCELLED
        self.storage.save()
        return reservation

    def check_in(self, reservation_id: str) -> Reservation:
        reservation = self._get_reservation(reservation_id)
        if reservation.status != ReservationStatus.CONFIRMED:
            raise ValueError("Somente reservas confirmadas podem realizar check-in.")
        reservation.status = ReservationStatus.CHECKED_IN
        # Ensure a comanda exists for incidental charges
        if not reservation.comanda_id:
            reservation.comanda_id = self._create_comanda(reservation_id)
        self.storage.save()
        return reservation

    def check_out(self, reservation_id: str) -> Reservation:
        reservation = self._get_reservation(reservation_id)
        if reservation.status != ReservationStatus.CHECKED_IN:
            raise ValueError("Somente reservas com check-in podem realizar check-out.")
        if reservation.balance() > 0:
            raise ValueError("Não é possível realizar check-out com saldo pendente.")
        reservation.status = ReservationStatus.COMPLETED
        self.storage.save()
        return reservation

    def register_payment(self, reservation_id: str, amount: float) -> Reservation:
        if amount <= 0:
            raise ValueError("Valor do pagamento deve ser positivo.")
        reservation = self._get_reservation(reservation_id)
        reservation.register_payment(amount)
        self.storage.save()
        return reservation

    # ------------------------------------------------------------------
    # Comanda management
    # ------------------------------------------------------------------
    def _create_comanda(self, reservation_id: str) -> str:
        comanda_id = self._generate_id("cmd")
        comanda = Comanda(comanda_id=comanda_id, reservation_id=reservation_id)
        self.storage.comandas[comanda_id] = comanda
        self.storage.save()
        reservation = self._get_reservation(reservation_id)
        reservation.comanda_id = comanda_id
        return comanda_id

    def add_comanda_item(self, reservation_id: str, product_id: str, quantity: int) -> Comanda:
        reservation = self._get_reservation(reservation_id)
        if reservation.status not in {ReservationStatus.CHECKED_IN, ReservationStatus.CONFIRMED}:
            raise ValueError("Somente reservas ativas podem adicionar itens de comanda.")
        if product_id not in self.storage.products:
            raise ValueError("Produto inválido.")
        if quantity <= 0:
            raise ValueError("Quantidade deve ser positiva.")

        if not reservation.comanda_id:
            comanda_id = self._create_comanda(reservation_id)
        else:
            comanda_id = reservation.comanda_id

        comanda = self.storage.comandas[comanda_id]
        for item in comanda.items:
            if item.product_id == product_id:
                item.quantity += quantity
                break
        else:
            comanda.items.append(ComandaItem(product_id=product_id, quantity=quantity))

        self.storage.save()
        return comanda

    def comanda_total(self, reservation_id: str) -> float:
        reservation = self._get_reservation(reservation_id)
        if not reservation.comanda_id:
            return 0.0
        comanda = self.storage.comandas[reservation.comanda_id]
        return comanda.total_value(self.storage.products)

    # ------------------------------------------------------------------
    # Dashboards
    # ------------------------------------------------------------------
    def reservation_dashboard(self) -> Dict[str, int]:
        """Return a summary with reservations per status."""
        counter = Counter(res.status.value for res in self.storage.list_reservations())
        return dict(counter)

    def accommodation_dashboard(self) -> List[Dict[str, object]]:
        """Return occupancy information grouped by accommodation type."""
        type_lookup = self.storage.accommodation_types
        reservations_by_accommodation: Dict[str, List[Reservation]] = defaultdict(list)
        for reservation in self.storage.list_reservations():
            if reservation.status in {ReservationStatus.CANCELLED, ReservationStatus.COMPLETED}:
                continue
            reservations_by_accommodation[reservation.accommodation_id].append(reservation)

        dashboard: Dict[str, Dict[str, object]] = {}
        for accommodation in self.storage.list_accommodations():
            type_info = type_lookup.get(accommodation.type_id)
            type_name = type_info.name if type_info else "Desconhecido"
            entry = dashboard.setdefault(
                type_name,
                {
                    "type_id": accommodation.type_id,
                    "type_name": type_name,
                    "total_units": 0,
                    "occupied_units": 0,
                    "available_units": 0,
                },
            )
            entry["total_units"] += 1
            active_reservations = reservations_by_accommodation.get(accommodation.accommodation_id)
            if active_reservations:
                entry["occupied_units"] += 1
            else:
                entry["available_units"] += 1

        return list(dashboard.values())

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------
    def list_reservations(self) -> List[Reservation]:
        return list(self.storage.list_reservations())

    def list_accommodations(self) -> List[Accommodation]:
        return list(self.storage.list_accommodations())

    def list_products(self) -> List[Product]:
        return list(self.storage.list_products())

    def list_clients(self) -> List[Client]:
        return list(self.storage.list_clients())
