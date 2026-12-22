"""Redessine en français les matrices de confusion à partir des fichiers de résultats.

Aucune donnée de test n'est relue : les effectifs viennent de results/test_final.csv,
results/confusion_multiclasse_test.csv (TR4) et results/test.csv (TR5).
Usage, depuis la racine : python outils/figures_fr.py
"""
import pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
plt.rcParams.update({"font.family": "DejaVu Serif", "font.size": 10})


def matrice(m, etiquettes, titre, sortie, rotation=0):
    fig, ax = plt.subplots(figsize=(5.2 if len(etiquettes) == 2 else 6.4, 4.4 if len(etiquettes) == 2 else 5.2))
    ax.imshow(m, cmap="Blues", norm=matplotlib.colors.LogNorm(vmin=1, vmax=max(m.max(), 10)) if m.max() > 100 else None)
    for i in range(m.shape[0]):
        for j in range(m.shape[1]):
            v = m[i, j]
            ax.text(j, i, f"{v:,}".replace(",", "\u202f"), ha="center", va="center",
                    color="white" if v > m.max() / 8 else "black", fontsize=11, fontweight="bold" if i == j else None)
    ax.set_xticks(range(len(etiquettes)), etiquettes, rotation=rotation, ha="right" if rotation else "center")
    ax.set_yticks(range(len(etiquettes)), etiquettes)
    ax.set_xlabel("Classe prédite"); ax.set_ylabel("Classe réelle"); ax.set_title(titre, fontsize=10)
    fig.tight_layout(); fig.savefig(sortie, dpi=200); plt.close(fig)


def main():
    t = pd.read_csv(ROOT / "TR4_ids/results/test_final.csv").iloc[0]
    matrice(np.array([[t.tn, t.fp], [t.fn, t.tp]]).astype(int), ["Bénin", "Malveillant"],
            "Forêt aléatoire, seuil 0,56, test (9 468 flux)", ROOT / "TR4_ids/figures/confusion_binaire.png")
    c = pd.read_csv(ROOT / "TR4_ids/results/confusion_multiclasse_test.csv", index_col=0)
    noms = {"Autre_malveillant": "Autre malveillant", "Benin": "Bénin", "C&C": "C&C",
            "PartOfAHorizontalPortScan": "Balayage horizontal"}
    matrice(c.to_numpy(), [noms[x] for x in c.columns], "Forêt aléatoire multiclasse, test",
            ROOT / "TR4_ids/figures/confusion_multiclasse.png", rotation=30)
    s = pd.read_csv(ROOT / "TR5_spam/results/test.csv").iloc[0]
    matrice(np.array([[s.tn, s.fp], [s.fn, s.tp]]).astype(int), ["Légitime", "Pourriel"],
            "SVM TF-IDF (1,1), seuil 0,805, test (1 115 SMS)", ROOT / "TR5_spam/figures/confusion_test.png")
    print("figures redessinées")


if __name__ == "__main__":
    main()
