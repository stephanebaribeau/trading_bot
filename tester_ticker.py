import argparse
from turtle import listen
import pandas as pd
from donnees_alpaca import charger_intraday
from donnees_nouvelles import charger_nouvelles
from orb import simuler_orb
from orb_categories import categories_par_jour, statistiques


def simuler(ticker):
    """ Simule l'ORB sur 5 ans pour un titre, avec les catégories de nouvelles de chaque ticker. """
    df = charger_intraday(ticker)
    if df.empty:
        return pd.DataFrame()
    liste_jours = sorted(set(df.index.date))
    cats = categories_par_jour(charger_nouvelles(ticker), liste_jours)

    trades = []
    for jour, barres in df.groupby(df.index.date):
        if jour not in cats:
            continue
        trade = simuler_orb(barres)
        if trade is not None:
            trades.append({"jour": jour, "ticker": ticker, "categories": cats[jour], **trade})
    return pd.DataFrame(trades)


def main():
    parser = argparse.ArgumentParser(description="Teste la stratégie sur des titres qui ne sont pas dans la liste du bot")
    parser.add_argument("tickers", nargs="+", help="un ou plusieurs symboles, ex. : AMZN GOOGL")
    args = parser.parse_args()

    for ticker in args.tickers:
        ticker = ticker.upper()
        print(f"\n=== {ticker} ===")
        try:
            trades = simuler(ticker)
        except Exception as erreur:
            print(f"Impossible de tester {ticker} : {erreur}")
            continue
        if trades.empty:
            print("Aucune donnée : vérifie que le symbole existe sur une bourse américaine. ")
            continue

        tous = statistiques(trades)
        print(f"ORB de base    : {tous['trades']:>5} trades, {tous['esperance_R']:+.3f} R par trade")

        baisses = trades[trades["categories"].apply(lambda c: "baisse_analyste" in c)]
        if baisses.empty:
            print("Baisse d'analyste : aucun trade")
        else:
            b = statistiques(baisses)
            print(f"Baisse d'analyste : {b['trades']:>5} trades, {b['esperance_R']:+.3f} R par trade")


        if __name__ == "__main__":
            main()