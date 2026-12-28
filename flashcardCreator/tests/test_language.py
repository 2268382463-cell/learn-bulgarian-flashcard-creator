import configparser
import runpy
import unittest
from unittest.mock import Mock, patch

import deepl

from flashcardcreator import language, userinput


class TestLanguage(unittest.TestCase):
    def setUp(self):
        settings = configparser.ConfigParser(interpolation=None, delimiters=('=',))
        settings.optionxform = str
        self.settings = settings
        replace_settings = patch.object(language, 'settings', settings)
        replace_settings.start()
        self.addCleanup(replace_settings.stop)

    def test_defaults(self):
        self.assertEqual(language.translation_languages(), ('BG', 'EN-GB'))
        self.assertEqual(language.prompt('Choose Element'), 'Choose Element')

    def test_dialog(self):
        self.settings.read_string(
            '[prompts]\nFlash card creator = Tarjetas\n'
            'Please write the final translation for {word} = Traduce {word} (100%)')
        with patch.object(userinput.tk, 'Tk'), \
                patch.object(userinput.simpledialog, 'askstring') as ask:
            ask.return_value = 'casa'
            self.assertEqual(userinput.ask_user_for_translation('къща', 'hogar'), 'casa')
            ask.assert_called_once_with('Tarjetas', 'Traduce къща (100%)', initialvalue='hogar')

    def test_translated_word_types_keep_their_internal_values(self):
        self.settings.read_string(
            '[prompts]\nexpression = expresión\nautomatic = automático')
        dialog = Mock()
        with patch.object(userinput.tk, 'Label'), patch.object(userinput.tk, 'Entry'), \
                patch.object(userinput.ttk, 'Combobox') as combo:
            userinput.EnterWordAndTypeDialog.body(dialog, None)
            values = combo.call_args.kwargs['values']
            combo.return_value.current.assert_called_once_with(values.index('automático'))
            combo.return_value.current.return_value = values.index('expresión')
            dialog.word_entry.get.return_value = 'добър ден'
            userinput.EnterWordAndTypeDialog.apply(dialog)
            self.assertEqual(dialog.result, ('добър ден', 'expression'))

    def test_deepl_languages_and_dictionary(self):
        # Load the module in isolation, without reading API keys or calling either service.
        def fake_keys(config, *args, **kwargs):
            config.read_dict({'DEFAULT': {'deepl': 'sample', 'pons_online_dictionary': 'sample'}})

        with patch.object(configparser.ConfigParser, 'read', fake_keys), \
                patch.object(deepl, 'Translator') as client, \
                patch('flashcardcreator.ponsonlinedictionary.OnlineDictionary') as dictionary:
            translate = runpy.run_module('flashcardcreator.translator')['translate_text']
            deepl_translate = client.return_value.set_app_info.return_value.translate_text
            lookup = dictionary.return_value.get_target_single_word_translations_from
            lookup.return_value = ['home']
            deepl_translate.return_value = deepl.TextResult('house', 'BG', 4)
            self.assertEqual(set(translate('къща').split(', ')), {'house', 'home'})
            deepl_translate.assert_called_once_with('къща', source_lang='BG', target_lang='EN-GB')
            self.settings.read_string('[deepl]\nsource_lang = de\ntarget_lang = es')
            deepl_translate.return_value = deepl.TextResult('casa', 'DE', 4)
            self.assertEqual(translate('Haus'), 'casa')
            deepl_translate.assert_called_with('Haus', source_lang='DE', target_lang='ES')
            lookup.assert_called_once_with('къща')
