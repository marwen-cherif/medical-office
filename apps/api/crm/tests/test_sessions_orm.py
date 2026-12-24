"""Les sessions ORM partagent la connexion de l'application."""

import gc

from crm import repo


def test_ecriture_en_cours_survit_au_ramasse_miettes(test_db):
    """Une session ORM abandonnée ne doit pas annuler l'écriture suivante."""
    pr = repo.create_prestataire(test_db, repo.Prestataire(id=None, nom="Labo"))
    test_db.execute("UPDATE prestataires SET notes = 'x' WHERE id = ?", (pr.id,))
    gc.collect()
    test_db.commit()

    assert repo.get_prestataire(test_db, pr.id).notes == "x"
