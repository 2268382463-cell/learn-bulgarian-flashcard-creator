"""Language preferences shared by the command line, dialogs and translator."""
from configparser import ConfigParser

from flashcardcreator.util import convert_to_absolute_path


settings = ConfigParser(interpolation=None, delimiters=('=',))
settings.optionxform = str
settings.read(convert_to_absolute_path('conf/language.ini'), encoding='utf-8')


def prompt(english):
    """Use the English wording for messages not yet translated."""
    return settings.get('prompts', english, fallback=english)


def translation_languages():
    """Return the DeepL language pair, independently of the prompt language."""
    source = settings.get('deepl', 'source_lang', fallback='BG')
    target = settings.get('deepl', 'target_lang', fallback='EN-GB')
    return source.upper(), target.upper()
