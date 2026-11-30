from places import places_acceptables


def message_reservation(reservees, demande):
    retenues = places_acceptables(reservees, demande)
    return "confirmée" if retenues else "refusée"
