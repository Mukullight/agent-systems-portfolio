"""Makes data/*.yml available to the templates as `data.<file name>`."""
from pathlib import Path

import yaml

DATA = Path(__file__).parent / 'data'


def on_env(env, config, files):
    env.globals['data'] = {f.stem: yaml.safe_load(f.read_text(encoding='utf-8')) for f in DATA.glob('*.yml')}
    return env
