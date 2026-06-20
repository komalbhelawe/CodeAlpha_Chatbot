import math
import os
import sqlite3
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from models.nlp_utils import preprocess_question


@dataclass
class FAQItem:
    id: int
    question: str
    answer: str
    preprocessed: str


class SimilarityModel:
    def __init__(self, db_path: str, threshold: float = 0.25):
        self.db_path = db_path
        self.threshold = threshold
        self.faqs: List[FAQItem] = []
        self.vectorizer: Optional[TfidfVectorizer] = None
        self.matrix = None
        self._load_and_build()

    def _get_db(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _load_faqs(self) -> List[FAQItem]:
        conn = self._get_db()
        cur = conn.cursor()
        cur.execute("SELECT id, question, answer FROM faqs")
        rows = cur.fetchall()
        conn.close()

        items: List[FAQItem] = []
        for r in rows:
            pre = preprocess_question(r["question"])
            items.append(FAQItem(id=r["id"], question=r["question"], answer=r["answer"], preprocessed=pre))
        return items

    def _load_and_build(self):
        self.faqs = self._load_faqs()
        questions = [f.preprocessed for f in self.faqs]

        # If empty, create a harmless vectorizer
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2))
        if questions:
            self.matrix = self.vectorizer.fit_transform(questions)
        else:
            self.matrix = None

    def rebuild(self):
        self._load_and_build()

    def answer(self, user_question: str) -> Dict:
        if not self.faqs or self.matrix is None or self.vectorizer is None:
            return {
                "answer": "I couldn't find an exact answer. Please contact support.",
                "faq_id": None,
                "score": 0.0,
                "is_answered": False,
            }

        pre = preprocess_question(user_question)
        q_vec = self.vectorizer.transform([pre])

        sims = cosine_similarity(q_vec, self.matrix).flatten()
        best_idx = int(np.argmax(sims))
        best_score = float(sims[best_idx])

        if best_score >= self.threshold:
            best = self.faqs[best_idx]
            return {
                "answer": best.answer,
                "faq_id": best.id,
                "score": best_score,
                "is_answered": True,
            }

        return {
            "answer": "I couldn't find an exact answer. Please contact support.",
            "faq_id": None,
            "score": best_score,
            "is_answered": False,
        }

