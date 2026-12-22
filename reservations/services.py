
def dates_valides(date_arrivee, date_depart):
    """
    Vérifie que la date de départ est après la date d'arrivée.
    """
    return date_arrivee < date_depart


def periodes_se_chevauchent(
    debut1, fin1,
    debut2, fin2
):
    """
    Vérifie si deux périodes de réservation se chevauchent.

    La date de départ n'est pas incluse dans le séjour.
    """
    return debut1 < fin2 and debut2 < fin1


def chambre_disponible(
    date_arrivee,
    date_depart,
    reservations_existantes
):
    """
    Vérifie si une chambre est disponible pour une période.

    reservations_existantes est une liste de tuples :
    (date_arrivee, date_depart)
    """
    if not dates_valides(date_arrivee, date_depart):
        return False

    for debut, fin in reservations_existantes:
        if periodes_se_chevauchent(
            date_arrivee,
            date_depart,
            debut,
            fin
        ):
            return False

    return True
