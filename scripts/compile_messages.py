"""
Compile every ``django.po`` file into the ``django.mo`` file Django reads.

Run it after editing a translation. It does the job of Django's
``compilemessages`` without needing GNU gettext on the machine::

    uv run --with polib python scripts/compile_messages.py
"""

from pathlib import Path

import polib

LOCALE = Path(__file__).parent.parent / "src/drf_standardized_responses/locale"

for source in sorted(LOCALE.glob("*/LC_MESSAGES/django.po")):
    polib.pofile(str(source)).save_as_mofile(str(source.with_suffix(".mo")))
    print(source.relative_to(LOCALE))
