"""
Module de stockage des vecteurs pour la recherche RAG.

Pour passer à une base vectorielle (ex. pgvector), créer une classe avec la même
méthode scores_sens(vecteur_question), puis la renvoyer dans charger_stockage().
search.py n'a pas besoin d'être modifié.
"""

import numpy as np


class StockageNumpy:
    """Stockage des vecteurs avec NumPy."""
    
    def __init__(self, chemin="data/vectors.npy"):
        """Charge le tableau de vecteurs depuis le fichier .npy."""
        self.V = np.load(chemin)
    
    def scores_sens(self, vecteur_question):
        """
        Calcule les scores de similarité cosinus entre la question et tous les documents.
        
        Args:
            vecteur_question: Vecteur de la question (dimension 384)
            
        Returns:
            Tableau de scores (un par document, dans le même ordre que chunks.jsonl)
        """
        return self.V @ vecteur_question
    
    @property
    def taille(self):
        """Nombre de vecteurs stockés."""
        return len(self.V)


def charger_stockage():
    """
    Charge le stockage des vecteurs.
    
    Returns:
        Une instance de StockageNumpy (ou une classe compatible avec pgvector plus tard)
    """
    return StockageNumpy()