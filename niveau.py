import argparse
from datetime import datetime, timedelta
from alpaca.data.requests import NewsRequest, StockLatestTradeRequest
from alpaca.data.enums import DataFeed
from bot import (NEW_YORK, client_nouvelles, client_prix, maintenant, nombre_actions, seance_du_jour, zone_ouverture)
from categories import classer


def baisses_analyste(ticker, veille, ouverture):
    """ Titres des baisses d'analyste ciblées publiées entre 16h la veille et 9h30. """
    debut = datetime(veille.year, veille.month, veille.day, 16,0, tzinfo=NEW_YORK)
    requete = NewsRequest(symbols=ticker, start=debut, end=ouverture)
    articles = client_nouvelles.get_news(requete).data["news"]
    return [a.headline for a in article if debut <= a.created_at < ouverture and len(a.symbols) <= 2 and classer(a.headline) == "baisse_analyste"]


def main():
    parser = argparse.ArgumentParser(description="Niveau ORB du jour pour un titre")
    parser.add_argument("ticker", help="le symbole, ex. : AMZN")
    parser.add_argument("--capital", type=float, default=10_000, help="la valeur de ton compte, en $ (10 000$ par defaut)")
    args = parser.parse_args()
    ticker = args.ticker.upper()

    seance = seance_du_jour()
    if seance is None:
        print("La bourse est fermée aujourd'hui.")
        return
    veille, ouverture, fermeture = seance
    fin_zone = ouverture + timedelta(minutes=15)
    if maintenant() < fin_zone:
        print(f"Trop tôt : la zone d'ouverture sera connue à {fin_zone:%H:%M}.")
        return

    zone = zone_ouverture(ticker, ouverture)
    if zone is None:
        print(f"Zone d'ouverture incomplète pour {ticker} (symbole invalide ou peu de transactions sur IEX).")
        return
    haut, bas = zone

    entree = round(haut + 0.01, 2)
    stop = round(bas, 2)
    risque = entree - stop
    actions = nombre_actions(args.capital, entree, stop)
    dernier = client_prix.get_stock_trades(StockLatestTradeRequest(symbol_or_symbols=ticker, feed=DataFeed.IEX))[ticker].price

    print(f"=== {ticker} : niveaux du {ouverture:%Y-%m-%d} ===")
    print(f"Zone d'ouverture   : haut {haut:.2f} $, bas {bas:.2f} $")
    print(f"Entrée (stop achat): {entree:.2f} $")
    print(f"Stop de protection : {stop:.2f} $")
    print(f"Risque par action  : {risque:.2f} $ ({risque / entree * 100:.2f} % du prix)")
    print(f"Sortie prévue      : à la fermeture, vers {fermeture - timedelta(minutes=5):%H:%M}")

    print(f"\nPour un compte de {args.capital:,.0f} $ (1 % de risque, 25 % maximum par position) :")
    print(f"Actions            : {actions}")
    print(f"Valeur de la position : {actions * entree:,.2f} $")
    print(f"Perte si le stop est touché : environ {actions * risque:,.2f} $")

    print(f"\nDernier prix       : {dernier:.2f} $", end="  ")
    if dernier > haut:
        print("(le haut est déjà cassé)")
    elif dernier < bas:
        print("(sous la zone : le stop serait déjà touché)")
    else:
        print("(dans la zone : en attente d'une cassure)")

    baisses = baisses_analyste(ticker, veille, ouverture)
    print("\nCondition de la stratégie (baisse d'analyste avant l'ouverture) : ")
    if baisses:
        print("  ✅ Remplie :")
        for titre in baisses:
            print(f"     - {titre}")
    else:
        print("  ❌ Non remplie : sans baisse d'analyste, c'est l'ORB de base, sans avantage mesuré.")


if __name__ == "__main__":
    main()