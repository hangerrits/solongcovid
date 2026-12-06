# So long Covid (website)

- `content/`  de teksten (één .md-bestand per notitie)
- `site/build.py`  bouwt de site uit `content/`
- `site/style.css`  het ontwerp
- `site/dist/`  de kant-en-klare website

Bouwen:      cd site && python3 build.py
Bekijken:    cd site/dist && python3 -m http.server 8000   (daarna localhost:8000)
