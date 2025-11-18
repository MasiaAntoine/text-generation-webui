import json
from pathlib import Path
from modules import shared
import yaml
import time
from pathlib import Path as _Path
import gradio as gr

_translations = {}
_current = 'en'


def _load(lang: str):
    global _translations, _current
    _translations = {}
    _current = lang

    # Look for translations in user_data/translations first
    base_paths = [Path('user_data') / 'translations', Path(__file__).resolve().parent / '..' / 'user_data' / 'translations']

    for base in base_paths:
        p = Path(base) / f"{lang}.json"
        if p.exists():
            try:
                with open(p, 'r', encoding='utf-8') as f:
                    _translations = json.load(f)
                return
            except Exception:
                _translations = {}
                return

    # If not found, leave translations empty (fallback to identity)
    _translations = {}


def t(msg: str) -> str:
    # Return translated string if exists, otherwise original.
    # Support dotted keys for nested JSON objects, e.g. 'session.toggle_light_dark_theme'.
    if not msg:
        return msg

    # Direct lookup first (for backward compatibility)
    if isinstance(_translations, dict) and msg in _translations:
        return _translations[msg]

    # If dotted, traverse nested dicts
    if '.' in msg and isinstance(_translations, dict):
        parts = msg.split('.')
        node = _translations
        for p in parts:
            if isinstance(node, dict) and p in node:
                node = node[p]
            else:
                return msg
        # If final node is a string, return it; else fallback to msg
        if isinstance(node, str):
            return node
        else:
            return msg

    # fallback: return the key itself
    return msg


def set_language(lang: str):
    try:
        _load(lang)
    except Exception:
        pass


# Initialize from shared settings
try:
    set_language(shared.settings.get('language', 'en'))
except Exception:
    set_language('en')


def list_languages():
    """Return a sorted list of available language codes based on files in user_data/translations."""
    p = Path('user_data') / 'translations'
    if not p.exists():
        return []
    langs = [f.stem for f in p.glob('*.json') if f.is_file()]
    return sorted(langs)


def apply_language_and_get_template(lang: str):
    """Set the language and return a translated instruction template if present.

    Returns empty string if no translated template found.
    """
    set_language(lang)
    # Common keys where a translated instruction template could be stored
    for key in ('instruction_template_str', 'instruction_template'):
        if key in _translations and _translations.get(key):
            return _translations.get(key)

    return ''


def set_language_and_persist(lang: str):
    """Set the language, persist it to shared.settings, and return the active language code."""
    try:
        # persist the language setting as well
        set_language(lang)
        shared.settings['language'] = lang
        return lang
    except Exception:
        return ''


def prepare_save_language_file(lang: str):
    """Prepare a YAML file with the language selection and ensure folder exists.

    Returns (contents, filename, root, gr.update(visible=True)) to feed the file_saver UI.
    """
    try:
        # Persist in memory
        set_language(lang)
        shared.settings['language'] = lang

        # Ensure folder exists
        folder = _Path('user_data/session-settings')
        folder.mkdir(parents=True, exist_ok=True)

        # Prepare contents
        data = {'language': lang, 'saved_at': int(time.time())}
        contents = yaml.dump(data, sort_keys=False, allow_unicode=True)

        filename = f'language-{lang}.yaml'
        root = str(folder.as_posix()) + '/' if not str(folder).endswith('/') else str(folder)

        return [contents, filename, root, gr.update(visible=True)]
    except Exception:
        return ['', '', '', gr.update(visible=False)]


def prepare_session_ui_updates(lang: str):
    """Set language and return a list of gr.update(...) objects for session UI components.

    Order of returned items matches expected outputs in UI wiring:
    settings_markdown, toggle_dark_mode, show_two_notebook_columns, paste_to_attachment,
    include_past_attachments, language_dropdown, extensions_markdown, save_settings,
    reset_interface, extensions_menu, bool_menu
    """
    try:
        set_language(lang)
        # Persist the language selection
        shared.settings['language'] = lang

        # Markdown headings: include markdown prefix
        settings_md = f"## {t('session.settings')}"
        extensions_md = f"## {t('session.extensions_and_flags')}"

        return [
            gr.update(value=settings_md),
            # Buttons use `value` for their displayed text
            gr.update(value=t('session.toggle_light_dark_theme')),
            # Checkboxes and dropdowns use `label`
            gr.update(label=t('session.show_two_notebook_columns')),
            gr.update(label=t('session.turn_long_pasted_text_into_attachments_in_chat')),
            gr.update(label=t('session.include_past_attachments_search_results')),
            gr.update(label=t('session.language')),
            gr.update(value=extensions_md),
            gr.update(value=t('session.save_extensions_settings_to_user_data_settings_yaml')),
            gr.update(value=t('session.apply_flags_extensions_and_restart')),
            gr.update(label=t('session.available_extensions')),
            gr.update(label=t('session.boolean_command_line_flags')),
        ]
    except Exception:
        # If something fails, return no-op updates
        return [gr.update() for _ in range(11)]
