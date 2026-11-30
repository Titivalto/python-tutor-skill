def places_acceptables(reservees, demande, capacite=10):
    if reservees + demande <= capacite:
        return demande
    return 0
