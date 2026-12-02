import unittest

from mapago_tools.bots import bot_configs, create_bots
from mapago_tools import compare_four_policies as comparison
from mapago_tools.compare_four_policies import match_configs


class CallRegistrationTests(unittest.TestCase):
    def test_call_counts_include_only_executed_public_events(self):
        archive = {'steps': [{'actions': [
            {'seat': 0, 'action': {'type': 1}},  # A chi request lost to seat 1's pon.
            {'seat': 1, 'action': {'type': 2}}],
            'events': [{'event': {'type': 'pon', 'actor': 1}}]},
            {'actions': [], 'events': [{'event': {'type': 'ankan', 'actor': 0}}]}]}
        self.assertEqual(comparison.executed_calls(archive, 0),
                         {'chi': 0, 'pon': 0, 'daiminkan': 0, 'ankan': 1, 'kakan': 0})
        self.assertEqual(comparison.executed_calls(archive, 1)['pon'], 1)

    def test_invalid_policy_types_remain_value_errors(self):
        for name in (None, 3, [], {}):
            with self.subTest(name=name), self.assertRaises(ValueError):
                bot_configs([name] * 4, 1)

    def test_call_wrapper_has_distinct_version_and_keeps_legacy(self):
        config = bot_configs(['rule-based-calls'] * 4, 1)
        self.assertEqual({row['version'] for row in config}, {'rule-based-calls-v1'})
        bots = create_bots(config)
        self.assertEqual([bot.policy for bot in bots], ['rule-based-calls-v1'] * 4)
        self.assertEqual(bot_configs(['rule-based'] * 4, 1)[0]['version'], 'rule-based-v1')

    def test_calls_comparison_rotates_new_policies_and_preserves_models(self):
        configs = list(match_configs(1, 99, calls=True))
        self.assertEqual(len(configs), 4)
        for config in configs:
            self.assertTrue(all(bot['name'].endswith('-calls') for bot in config['bots']))
            for bot in config['bots']:
                if bot['name'] == 'mjsoul-imitation-calls':
                    self.assertEqual(bot['settings']['base_policy_version'], 'mjsoul-imitation-v1')
                    self.assertIn('model_path', bot['settings'])

    def test_tampered_wrapper_or_base_version_is_rejected(self):
        for field in ('version', 'base_policy_version', 'call_policy'):
            config = bot_configs(['rule-based-calls'] * 4, 1)
            if field == 'version':
                config[0][field] = 'wrong'
            else:
                config[0]['settings'][field] = 'wrong'
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'version mismatch'):
                create_bots(config)
