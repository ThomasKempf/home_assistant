def calculer_chauffe(maison):
    # Dictionnaire qui contiendra les besoins de chauffage de chaque pièce
    besoins = {}

    # Parcourt toutes les pièces de la maison
    # nom : nom de la pièce
    # piece : dictionnaire contenant les informations de la pièce
    for nom, piece in maison.items():

        # Ignore les éléments qui ne sont pas des dictionnaires
        if not isinstance(piece, dict):
            continue

        try:
            # Récupère la température actuelle de la pièce
            actuel = piece['temperature_actuel']

            # Récupère la température de consigne souhaitée
            consigne = piece['consigne_python']

            # Détermine si la pièce a besoin de chauffage :
            # - les deux températures doivent être renseignées (non None)
            # - la température actuelle doit être inférieure à la consigne
            # float() permet de comparer des nombres éventuellement stockés en chaînes
            besoins[nom] = (
                actuel is not None
                and consigne is not None
                and float(actuel) < float(consigne)
            )

        # En cas de donnée manquante ou incorrecte :
        # - KeyError : une clé est absente
        # - TypeError : type de donnée incompatible
        # - ValueError : conversion en nombre impossible
        # Dans ces cas, on considère que la pièce n'a pas besoin de chauffage
        except (KeyError, TypeError, ValueError):
            besoins[nom] = False

    # Fonction interne permettant de récupérer le statut d'une pièce
    # La clé principale est 'statue'.
    # Si elle n'existe pas, on utilise 'sattue' comme solution de secours.
    def statut(piece):
        return piece.get('statue', piece.get('sattue'))
    def manuel(piece):
            return piece.get('manuel')

    # Vérifie si au moins une pièce ayant le statut 'dominant'
    # a besoin de chauffage.
    # any() renvoie True dès qu'une pièce correspond à la condition.
    dominant_actif = any(
        besoins.get(nom, False)
        for nom, piece in maison.items()
        if isinstance(piece, dict) and statut(piece) == 'dominant'
    )

    # Dictionnaire qui contiendra le résultat final du calcul
    resultat = {}

    # Parcourt à nouveau toutes les pièces de la maison
    for nom, piece in maison.items():

        # Ignore les éléments qui ne sont pas des dictionnaires
        if not isinstance(piece, dict):
            continue

        # Détermine si la pièce doit effectivement chauffer :
        #
        # 1. La pièce doit avoir besoin de chauffage.
        #
        # 2. Deux possibilités :
        #    - La pièce est dominante : elle peut chauffer directement.
        #    - La pièce est soumise : elle ne peut chauffer que si
        #      au moins une pièce dominante a besoin de chauffage.
        #      ou key manuel == True.
        if (statut(piece) == 'dominant') or ((statut(piece) == 'soumis' and (dominant_actif or manuel(piece)))):
            chauffe = besoins[nom]

        # Enregistre le résultat directement dans le dictionnaire de la pièce
        piece['chauffe'] = chauffe
        print("TRUE_PIECE: ",nom,chauffe)
        # Enregistre également le résultat dans le dictionnaire retourné
        resultat[nom] = chauffe

    # Retourne le dictionnaire contenant l'état de chauffage de chaque pièce
    return resultat