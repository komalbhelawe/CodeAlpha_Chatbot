import re

import nltk
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import word_tokenize


# Cache downloads so we don't repeatedly run NLTK downloader during runtime.
_NLP_READY = False

# Loaded lazily
_STOPWORDS = None
_LEMMATIZER = WordNetLemmatizer()


def ensure_nltk_resources():
    global _NLP_READY
    if _NLP_READY:
        return

    # NLTK may request punkt_tab in some versions.
    for resource in ["tokenizers/punkt", "tokenizers/punkt_tab"]:
        try:
            nltk.data.find(resource)
        except LookupError:
            nltk.download(resource.split("/")[-1])

    for resource, downloader in [
        ("corpora/stopwords", "stopwords"),
        ("corpora/wordnet", "wordnet"),
    ]:
        try:
            nltk.data.find(resource)
        except LookupError:
            nltk.download(downloader)

    _NLP_READY = True


def clean_text(text: str) -> str:
    text = text.lower()
    # Remove punctuation / special characters.
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def preprocess_question(text: str) -> str:
    """Return a cleaned string suitable for TF-IDF."""
    global _STOPWORDS

    ensure_nltk_resources()

    # Load stopwords lazily; if corpora missing, just skip stopword removal.
    if _STOPWORDS is None:
        try:
            _STOPWORDS = set(stopwords.words("english"))
        except LookupError:
            _STOPWORDS = set()

    text = clean_text(text)
    tokens = word_tokenize(text)
    tokens = [t for t in tokens if t not in _STOPWORDS]
    tokens = [_LEMMATIZER.lemmatize(t) for t in tokens]
    tokens = [t for t in tokens if t.strip()]
    return " ".join(tokens)

