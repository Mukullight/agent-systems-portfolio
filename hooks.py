"""Makes data/*.yml available to the templates as `data.<file name>`, and adds a `python` filter for code excerpts."""
from pathlib import Path

import yaml
from markupsafe import Markup
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import PythonLexer

DATA = Path(__file__).parent / 'data'


def on_env(env, config, files):
    env.globals['data'] = {f.stem: yaml.safe_load(f.read_text(encoding='utf-8')) for f in DATA.glob('*.yml')}
    env.filters['python'] = lambda code: Markup(highlight(code, PythonLexer(), HtmlFormatter(nowrap=True)))
    return env
