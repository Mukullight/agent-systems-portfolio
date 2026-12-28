# Mukul Namagiri: agent systems portfolio

Live site: https://mukullight.github.io/agent-systems-portfolio/

A portfolio and CV focused on AI agents, evals and reliability.

```
pip install -r requirements.txt
mkdocs serve                    # preview at http://127.0.0.1:8000/agent-systems-portfolio/
python3 application/build.py    # rebuild the CV PDF and the link preview image (needs google-chrome and ImageMagick)
mkdocs gh-deploy                # publish to the gh-pages branch
```

| File | Used for |
| --- | --- |
| `data/work.yml` | Projects, on the Work and home pages |
| `data/steps.yml` | The traced agent step on the home page |
| `data/experience.yml` | Roles, skills, education, awards |
| `data/writing.yml` | Writing |
| `application/cv.html` | The CV, which has its own text |

Templates are in `theme/`, styles in `docs/assets/site.css`.
