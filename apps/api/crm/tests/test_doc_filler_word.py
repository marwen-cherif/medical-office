"""Choix de l'imprimante de Word : aucune instance de Word n'est lancee."""

from src.doc_filler import VIRTUAL_PRINTER, WordSession


class FakeSetup:
    """Boite de dialogue de Word : note chaque reglage dans l'ordre."""

    def __init__(self, calls, rejected=None):
        self.__dict__.update(calls=calls, rejected=rejected)

    def __setattr__(self, name, value):
        if name == self.rejected:
            raise RuntimeError("Erreur d'imprimante.")
        self.calls.append((name, value))

    def Execute(self):
        self.calls.append("Execute")


def _choose_printer(rejected=None):
    calls = []
    session = WordSession()
    session._word = type(
        "FakeWord", (), {"Dialogs": lambda self, _: FakeSetup(calls, rejected)}
    )()
    session._use_virtual_printer()
    return calls


def test_imprimante_par_defaut_de_windows_protegee_avant_le_choix():
    assert _choose_printer() == [
        ("DoNotSetAsSysDefault", 1),
        ("Printer", VIRTUAL_PRINTER),
        "Execute",
    ]


def test_sans_protection_aucune_imprimante_choisie(caplog):
    assert _choose_printer(rejected="DoNotSetAsSysDefault") == []
    assert "Erreur d'imprimante" in caplog.text


def test_imprimante_virtuelle_absente_sans_bloquer(caplog):
    assert "Execute" not in _choose_printer(rejected="Printer")
    assert "Erreur d'imprimante" in caplog.text
