import pytest

from anomalie_sotto_esame import Configurazione, analizza, carica


@pytest.fixture(scope="session")
def dati():
    return carica()


@pytest.fixture(scope="session")
def analisi(dati):
    return analizza(Configurazione(repliche=50), dati)
