import unittest

from mapago_tools.game import GameSession
from mapago_tools.match import MatchEngine, make_config, replay
from mapago_tools.rules import build_rule


class RuleSettingsTests(unittest.TestCase):
    def test_overrides_change_engine_rule_and_replay(self):
        config = make_config(mode='kyoku', rule='tenhou', rule_options={'sanchaho_is_draw': False})
        self.assertFalse(build_rule(config['rule'], config['rule_options']).sanchaho_is_draw)
        # Opening discard metadata exercises the actual engine, not only the builder.
        game = GameSession(seed=42, rule='tenhou', rule_options={'dealer_first_discard_is_tedashi': True})
        s = game.snapshot()
        drawn = s['state']['hands'][0][-1]
        action = next(a for a in s['actions'] if a['kind'] == 0 and a['tile_id'] == drawn)
        game.act(s['revision'], action['id'])
        first = next(x['event'] for x in game.events if x['event']['type'] == 'dahai')
        self.assertFalse(first['tsumogiri'])

    def test_invalid_settings_rejected(self):
        for options in ({'tobi': True}, {'kuikae_forbidden': 1}, [], 'bad'):
            with self.subTest(options=options), self.assertRaises(ValueError):
                make_config(rule_options=options)

    def test_game_modes_and_round_local_metadata(self):
        for mode in ('east', 'hanchan'):
            game = GameSession(seed=42, mode=mode, rule_options={'sanchaho_is_draw': False})
            seen = set()
            last_round = None
            while game.snapshot()['status'] != 'finished':
                s = game.snapshot()
                if last_round is None:
                    self.assertIsNone(s['previous_round'])
                elif last_round != s['round']['seq']:
                    self.assertIsNotNone(s['previous_round'])
                    self.assertEqual(len(s['previous_round']['deltas']), 4)
                last_round = s['round']['seq']
                seen.add((s['round']['bakaze'], s['round']['kyoku']))
                for seat in range(4):
                    self.assertEqual(len(s['discard_kinds'][seat]), len(s['state']['discards'][seat]))
                action = next((a for a in s['actions'] if a['kind'] in (4, 6)),
                              next((a for a in s['actions'] if a['kind'] == 0), s['actions'][0]))
                game.act(s['revision'], action['id'])
            self.assertIn(('E', 4), seen)
            if mode == 'hanchan':
                self.assertIn(('S', 4), seen)
            self.assertEqual(game.seat_replay()['mode'], mode)
            self.assertEqual(replay(game.archive)[0]['scores'], game.snapshot()['result']['scores'])
