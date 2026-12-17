# OneVisit

## Run
    pip install -r requirements.txt
    streamlit run app.py

OCR is optional: install the Tesseract program to enable it (images only).

## Groq key (free)
Create a key at https://console.groq.com/keys.
Online: app Settings > Secrets. Local: `.streamlit/secrets.toml`.

    GROQ_API_KEY = "paste-your-key"

Never commit the key to GitHub.

## Data
Files are encrypted in `data/<reference ID>/`. To delete a user's data, delete that folder.
The key is `data/secret.key`: anyone with access to this computer can read both, so protect it
and never commit `data/` to Git. Online demo: use sample documents only. Do not collect real documents from
others without HTTPS and access control.

## Before real use
Verify `services/*.json` against official sources and set `checked`.

## Not included yet
Cited retrieval, fees, draft official forms, in-app deletion, full Urdu
(service names, questions and results are in English).
