# FAQ Chatbot Assistant

A modern full-stack FAQ chatbot website.

## Tech stack
- Backend: Flask
- NLP: NLTK (tokenization, stopwords, lemmatization)
- Similarity: TF-IDF + cosine similarity (scikit-learn)
- Database: SQLite
- Frontend: Bootstrap 5 + Chart.js

## Setup
1) Create a virtual environment (recommended)

```bash
python -m venv .venv
.venv\Scripts\activate
```

2) Install dependencies

```bash
pip install -r requirements.txt
```

3) Start the server

```bash
python app.py
```

4) Open
- Home: http://localhost:5000/
- Chatbot: http://localhost:5000/chatbot
- Admin: http://localhost:5000/admin

## Notes
- On first run, the app seeds `database.db` with FAQs from `data/faqs.json`.
- When you add/edit/delete FAQs via the admin page, the similarity model is rebuilt.


