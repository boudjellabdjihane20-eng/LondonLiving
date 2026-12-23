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

from .forms import RechercheChambreForm


class TestRechercheChambreForm(SimpleTestCase):

    def test_formulaire_dates_valides(self):
        form = RechercheChambreForm(data={
            'ville': 'Alger',
            'type_logement': 'Studio',
            'budget_max': '30000',
            'date_arrivee': '2027-01-01',
            'date_depart': '2027-01-10',
        })

        self.assertTrue(form.is_valid())

    def test_formulaire_dates_invalides(self):
        form = RechercheChambreForm(data={
            'ville': 'Alger',
            'type_logement': 'Studio',
            'budget_max': '30000',
            'date_arrivee': '2027-01-10',
            'date_depart': '2027-01-01',
        })

        self.assertFalse(form.is_valid())

    def test_budget_negatif(self):
        form = RechercheChambreForm(data={
            'ville': 'Alger',
            'type_logement': 'Studio',
            'budget_max': '-100',
            'date_arrivee': '2027-01-01',
            'date_depart': '2027-01-10',
        })

        self.assertFalse(form.is_valid())

from django.core.files.uploadedfile import SimpleUploadedFile

from .forms import (
    CandidatureForm,
    PreferenceLogementForm,
    DocumentJustificatifForm,
    GarantForm,
)


class TestFormulairesCandidature(SimpleTestCase):

    def test_candidature_valide(self):
        form = CandidatureForm(data={
            'type_logement': 'Studio',
            'observations': 'Proche de l université'
        })
        self.assertTrue(form.is_valid())

    def test_preference_valide(self):
        form = PreferenceLogementForm(data={
            'borough': 'London',
            'budget_max': '30000'
        })
        self.assertTrue(form.is_valid())

    def test_budget_preference_negatif(self):
        form = PreferenceLogementForm(data={
            'borough': 'London',
            'budget_max': '-100'
        })
        self.assertFalse(form.is_valid())

    def test_document_pdf_valide(self):
        fichier = SimpleUploadedFile(
            'justificatif.pdf',
            b'%PDF-1.4\nContenu de test',
            content_type='application/pdf'
        )

        form = DocumentJustificatifForm(
            data={'type_document': 'Identité'},
            files={'fichier': fichier}
        )

        self.assertTrue(form.is_valid())

    def test_document_extension_invalide(self):
        fichier = SimpleUploadedFile(
            'document.exe',
            b'Contenu de test',
            content_type='application/octet-stream'
        )

        form = DocumentJustificatifForm(
            data={'type_document': 'Autre'},
            files={'fichier': fichier}
        )

        self.assertFalse(form.is_valid())

    def test_garant_valide(self):
        form = GarantForm(data={
            'nom': 'Martin',
            'prenom': 'Paul',
            'telephone': '0550000000',
            'email': 'paul@example.com',
            'adresse': 'London'
        })

        self.assertTrue(form.is_valid())

        self.assertFalse(form.is_valid())

    def test_garant_valide(self):
        form = GarantForm(data={
            'nom': 'Martin',
            'prenom': 'Paul',
            'telephone': '0550000000',
            'email': 'paul@example.com',
            'adresse': 'London'
        })

        self.assertTrue(form.is_valid())
        def test_garant_telephone_invalide(self):
            form = GarantForm(data={
               'nom': 'Martin',
               'prenom': 'Paul',
               'telephone': 'abc123',
               'email': 'paul@example.com',
               'adresse': 'London'
            })

        self.assertFalse(form.is_valid())

    def test_garant_nom_vide(self):
        form = GarantForm(data={
            'nom': '   ',
            'prenom': 'Paul',
            'telephone': '0550000000',
            'email': 'paul@example.com',
            'adresse': 'London'
        })

        self.assertFalse(form.is_valid())