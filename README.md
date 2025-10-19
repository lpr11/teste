# Sistema de Controle de Hotel

Aplicação em linha de comando para controlar hóspedes, acomodações, reservas, comandas e pagamentos. O sistema salva as informações em um arquivo JSON e oferece dashboards simples para acompanhamento de reservas e disponibilidade.

## Requisitos

* Python 3.10+

## Instalação

```bash
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate  # Windows
pip install -r requirements.txt  # (nenhuma dependência externa no momento)
```

## Uso

Execute o CLI diretamente com Python:

```bash
python main.py
```

Um arquivo `data/hotel_data.json` será criado automaticamente para armazenar os dados. Utilize o menu interativo para cadastrar clientes, acomodações, criar reservas, registrar check-in/check-out e gerenciar comandas com produtos.

### Funcionalidades principais

* Cadastro de clientes, tipos de acomodação, acomodações e produtos.
* Criação e confirmação de reservas com controle de adultos, crianças e pets.
* Validação de disponibilidade de acomodações e cálculo automático do valor da reserva.
* Registro de check-in e check-out com bloqueio se houver saldo pendente.
* Controle de comandas com itens consumidos e cálculo do total.
* Registro de pagamentos parciais ou totais.
* Dashboards de reservas por status e de ocupação por tipo de acomodação.
