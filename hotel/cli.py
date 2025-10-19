"""Command line interface for the hotel control system."""
from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Callable, Dict

from .models import ReservationStatus, parse_date
from .services import HotelService
from .storage import Storage

DATA_FILE = Path("data/hotel_data.json")


class MenuOption:
    def __init__(self, description: str, action: Callable[[], None]) -> None:
        self.description = description
        self.action = action


class HotelCLI:
    def __init__(self) -> None:
        self.storage = Storage(DATA_FILE)
        self.service = HotelService(self.storage)
        self.options: Dict[str, MenuOption] = {
            "1": MenuOption("Cadastrar cliente", self.register_client),
            "2": MenuOption("Cadastrar tipo de acomodação", self.register_accommodation_type),
            "3": MenuOption("Cadastrar acomodação", self.register_accommodation),
            "4": MenuOption("Cadastrar produto", self.register_product),
            "5": MenuOption("Criar reserva", self.create_reservation),
            "6": MenuOption("Confirmar reserva", self.confirm_reservation),
            "7": MenuOption("Registrar check-in", self.check_in),
            "8": MenuOption("Adicionar item na comanda", self.add_comanda_item),
            "9": MenuOption("Registrar pagamento", self.register_payment),
            "10": MenuOption("Registrar check-out", self.check_out),
            "11": MenuOption("Dashboard de reservas", self.show_reservation_dashboard),
            "12": MenuOption("Dashboard de acomodações", self.show_accommodation_dashboard),
            "13": MenuOption("Listar reservas", self.list_reservations),
            "14": MenuOption("Listar clientes", self.list_clients),
            "15": MenuOption("Listar acomodações", self.list_accommodations),
            "0": MenuOption("Sair", self.exit_program),
        }
        self.running = True

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------
    def _input_date(self, prompt: str) -> date:
        while True:
            raw = input(prompt + " (AAAA-MM-DD): ")
            try:
                return parse_date(raw)
            except ValueError:
                print("Data inválida. Utilize o formato AAAA-MM-DD.")

    def _input_float(self, prompt: str) -> float:
        while True:
            raw = input(prompt + ": ").replace(",", ".")
            try:
                return float(raw)
            except ValueError:
                print("Valor inválido. Tente novamente.")

    def _input_int(self, prompt: str) -> int:
        while True:
            raw = input(prompt + ": ")
            try:
                return int(raw)
            except ValueError:
                print("Número inválido. Tente novamente.")

    def _choose_reservation(self) -> str:
        reservations = self.service.list_reservations()
        if not reservations:
            raise ValueError("Nenhuma reserva cadastrada.")
        print("Reservas disponíveis:")
        for reservation in reservations:
            print(
                f"- {reservation.reservation_id} | Cliente {reservation.client_id} | "
                f"Acomodação {reservation.accommodation_id} | Status {reservation.status.value}"
            )
        return input("Informe o ID da reserva: ")

    # ------------------------------------------------------------------
    # Menu actions
    # ------------------------------------------------------------------
    def register_client(self) -> None:
        name = input("Nome: ")
        email = input("Email: ")
        phone = input("Telefone: ")
        document = input("Documento: ")
        client = self.service.register_client(name, email, phone, document)
        print(f"Cliente cadastrado com ID: {client.client_id}")

    def register_accommodation_type(self) -> None:
        name = input("Nome do tipo: ")
        description = input("Descrição: ")
        accommodation_type = self.service.register_accommodation_type(name, description)
        print(f"Tipo cadastrado com ID: {accommodation_type.type_id}")

    def register_accommodation(self) -> None:
        name = input("Nome: ")
        type_id = input("ID do tipo de acomodação: ")
        capacity_adults = self._input_int("Capacidade de adultos")
        capacity_children = self._input_int("Capacidade de crianças")
        allows_pets = input("Permite pets? (s/n): ").strip().lower() == "s"
        base_price = self._input_float("Valor base por diária")
        accommodation = self.service.register_accommodation(
            name=name,
            type_id=type_id,
            capacity_adults=capacity_adults,
            capacity_children=capacity_children,
            allows_pets=allows_pets,
            base_price=base_price,
        )
        print(f"Acomodação cadastrada com ID: {accommodation.accommodation_id}")

    def register_product(self) -> None:
        name = input("Nome do produto: ")
        price = self._input_float("Preço")
        product = self.service.register_product(name, price)
        print(f"Produto cadastrado com ID: {product.product_id}")

    def create_reservation(self) -> None:
        client_id = input("ID do cliente: ")
        accommodation_id = input("ID da acomodação: ")
        check_in = self._input_date("Data de check-in")
        check_out = self._input_date("Data de check-out")
        adults = self._input_int("Número de adultos")
        children = self._input_int("Número de crianças")
        pets = self._input_int("Número de pets")
        reservation = self.service.create_reservation(
            client_id=client_id,
            accommodation_id=accommodation_id,
            check_in=check_in,
            check_out=check_out,
            adults=adults,
            children=children,
            pets=pets,
        )
        print(f"Reserva criada com ID: {reservation.reservation_id} e valor total R$ {reservation.total_value:.2f}")

    def confirm_reservation(self) -> None:
        reservation_id = self._choose_reservation()
        reservation = self.service.confirm_reservation(reservation_id)
        print(f"Reserva {reservation.reservation_id} confirmada.")

    def check_in(self) -> None:
        reservation_id = self._choose_reservation()
        reservation = self.service.check_in(reservation_id)
        print(f"Check-in realizado para a reserva {reservation.reservation_id}.")

    def add_comanda_item(self) -> None:
        reservation_id = self._choose_reservation()
        product_id = input("ID do produto: ")
        quantity = self._input_int("Quantidade")
        comanda = self.service.add_comanda_item(reservation_id, product_id, quantity)
        total = comanda.total_value({p.product_id: p for p in self.service.list_products()})
        print(f"Item adicionado. Total parcial da comanda: R$ {total:.2f}")

    def register_payment(self) -> None:
        reservation_id = self._choose_reservation()
        amount = self._input_float("Valor do pagamento")
        reservation = self.service.register_payment(reservation_id, amount)
        print(f"Pagamento registrado. Saldo restante: R$ {reservation.balance():.2f}")

    def check_out(self) -> None:
        reservation_id = self._choose_reservation()
        reservation = self.service.check_out(reservation_id)
        print(f"Check-out concluído para a reserva {reservation.reservation_id}.")

    def show_reservation_dashboard(self) -> None:
        dashboard = self.service.reservation_dashboard()
        print("Reservas por status:")
        for status, count in dashboard.items():
            print(f"- {status}: {count}")

    def show_accommodation_dashboard(self) -> None:
        dashboard = self.service.accommodation_dashboard()
        print("Resumo de ocupação por tipo de acomodação:")
        for entry in dashboard:
            print(
                f"- {entry['type_name']}: {entry['occupied_units']} ocupadas / "
                f"{entry['available_units']} disponíveis (Total {entry['total_units']})"
            )

    def list_reservations(self) -> None:
        reservations = self.service.list_reservations()
        if not reservations:
            print("Nenhuma reserva cadastrada.")
            return
        for reservation in reservations:
            print(
                f"ID {reservation.reservation_id} | Cliente {reservation.client_id} | Acomodação {reservation.accommodation_id} | "
                f"Período {reservation.check_in} a {reservation.check_out} | Status {reservation.status.value} | "
                f"Valor total R$ {reservation.total_value:.2f} | Pago R$ {reservation.paid_value:.2f}"
            )

    def list_clients(self) -> None:
        clients = self.service.list_clients()
        if not clients:
            print("Nenhum cliente cadastrado.")
            return
        for client in clients:
            print(f"ID {client.client_id} | {client.name} | {client.email} | {client.phone}")

    def list_accommodations(self) -> None:
        accommodations = self.service.list_accommodations()
        if not accommodations:
            print("Nenhuma acomodação cadastrada.")
            return
        for accommodation in accommodations:
            print(
                f"ID {accommodation.accommodation_id} | {accommodation.name} | Tipo {accommodation.type_id} | "
                f"Capacidade adultos {accommodation.capacity_adults} | Crianças {accommodation.capacity_children} | "
                f"Pets {'sim' if accommodation.allows_pets else 'não'} | Base R$ {accommodation.base_price:.2f}"
            )

    def exit_program(self) -> None:
        self.running = False

    # ------------------------------------------------------------------
    def run(self) -> None:
        print("Sistema de Controle de Hotel")
        while self.running:
            print("\nSelecione uma opção:")
            for key, option in sorted(self.options.items(), key=lambda x: int(x[0]) if x[0].isdigit() else 99):
                print(f"{key} - {option.description}")
            choice = input("> ").strip()
            option = self.options.get(choice)
            if not option:
                print("Opção inválida.")
                continue
            try:
                option.action()
            except Exception as exc:  # noqa: BLE001 - CLI feedback
                print(f"Erro: {exc}")


def main() -> None:
    HotelCLI().run()


if __name__ == "__main__":
    main()
