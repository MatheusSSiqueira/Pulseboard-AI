"""`python -m pulseboard` abre a interface web com a marca Pulseboard AI."""

import sys

from .cli import web

raise SystemExit(web(sys.argv[1:]))
