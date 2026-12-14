

ANCIEN_VERS_NOUVEAU = {
    "Tanger-Tétouan": "Tanger-Tétouan-Al Hoceima",
    "Taza-Al Hoceima-Taounate": "Tanger-Tétouan-Al Hoceima",  # partiel, voir note
    "Oriental": "Oriental",
    "Fès-Boulemane": "Fès-Meknès",
    "Meknès-Tafilalet": "Fès-Meknès",  # partiel : la partie Tafilalet va vers Drâa-Tafilalet
    "Gharb-Chrarda-Beni Hssen": "Rabat-Salé-Kénitra",
    "Rabat-Salé-Zemmour-Zaer": "Rabat-Salé-Kénitra",
    "Tadla-Azilal": "Béni Mellal-Khénifra",
    "Chaouia-Ouardigha": "Casablanca-Settat",  # partiel
    "Grand Casablanca": "Casablanca-Settat",
    "Doukala-Abda": "Casablanca-Settat",  # partiel, voir note
    "Marrakech-Tensift-Al Haouz": "Marrakech-Safi",
    "Souss-Massa-Draâ": "Souss-Massa",  # partiel : la partie Draâ va vers Drâa-Tafilalet
    "Guelmim-Es Semara": "Guelmim-Oued Noun",  # partiel
    "Laâyoune-Boujdour-Sakia El Hamra": "Laâyoune-Saguia al Hamra",
    "Oued Ed-Dahab-Lagouira": "Dakhla-Oued ed Dahab",
}



def ajouter_nouvelle_region(df, colonne_region="Régions", nouvelle_colonne="region_nouvelle"):
    df = df.copy()
    df[nouvelle_colonne] = df[colonne_region].map(ANCIEN_VERS_NOUVEAU)
    non_trouves = df[df[nouvelle_colonne].isna()][colonne_region].unique()
    if len(non_trouves) > 0:
        print(f"⚠ Régions non reconnues (à vérifier manuellement) : {list(non_trouves)}")
    return df
