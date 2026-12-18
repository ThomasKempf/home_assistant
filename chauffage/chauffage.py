def calculer_chauffe(maison):
    besoins = {}
    for nom, piece in maison.items():
        if not isinstance(piece, dict):
            continue
        try:
            actuel = piece['temperature_actuel']
            consigne = piece['consigne_python']
            besoins[nom] = actuel is not None and consigne is not None and float(actuel) < float(consigne)
        except (KeyError, TypeError, ValueError):
            besoins[nom] = False
    def statut(piece):
        return piece.get('statue', piece.get('sattue'))
    dominant_actif = any(besoins.get(nom, False) for nom, piece in maison.items() if isinstance(piece, dict) and statut(piece) == 'dominant')
    resultat = {}
    for nom, piece in maison.items():
        if not isinstance(piece, dict):
            continue
        chauffe = besoins[nom] and (statut(piece) == 'dominant' or (statut(piece) == 'soumis' and dominant_actif))
        piece['chauffe'] = chauffe
        resultat[nom] = chauffe
    return resultat
