from django.test import TestCase

from datetime import date
from django.test import SimpleTestCase

from .services import (
    dates_valides,
    periodes_se_chevauchent,
    chambre_disponible
)


class TestDisponibilite(SimpleTestCase):

    def test_dates_valides(self):
        self.assertTrue(
            dates_valides(date(2027, 1, 1), date(2027, 1, 10))
        )

    def test_dates_invalides(self):
        self.assertFalse(
            dates_valides(date(2027, 1, 10), date(2027, 1, 1))
        )

    def test_periodes_chevauchantes(self):
        self.assertTrue(
            periodes_se_chevauchent(
                date(2027, 1, 1), date(2027, 1, 10),
                date(2027, 1, 8), date(2027, 1, 15)
            )
        )

    def test_periodes_sans_conflit(self):
        self.assertFalse(
            periodes_se_chevauchent(
                date(2027, 1, 1), date(2027, 1, 10),
                date(2027, 1, 10), date(2027, 1, 15)
            )
        )

    def test_chambre_indisponible(self):
        reservations = [
            (date(2027, 1, 1), date(2027, 1, 10))
        ]

        self.assertFalse(
            chambre_disponible(
                date(2027, 1, 5),
                date(2027, 1, 15),
                reservations
            )
        )

    def test_chambre_disponible(self):
        reservations = [
            (date(2027, 1, 1), date(2027, 1, 10))
        ]

        self.assertTrue(
            chambre_disponible(
                date(2027, 1, 10),
                date(2027, 1, 15),
                reservations
            )
        )


