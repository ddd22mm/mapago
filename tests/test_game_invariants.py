import unittest

from mapago_tools.bots import LegalBot
from mapago_tools.game import GameSession


class GameInvariantTests(unittest.TestCase):
    def test_public_hand_counts_include_post_call_discard_tile(self):
        game = GameSession(seed=0, paced=True)
        human = LegalBot('random-legal', 1)
        seen = set()
        while game.snapshot()['status'] != 'finished':
            snapshot = game.snapshot()
            self.assertEqual(snapshot['hand_counts'], [len(hand) for hand in game.engine.env.hands])
            self.assertTrue(all(hand == [] for hand in snapshot['state']['hands'][1:]))
            if snapshot['status'] == 'thinking':
                seat = snapshot['thinking_seat']
                latest = next(item['event'] for item in reversed(snapshot['events'])
                              if item['event'].get('actor') == seat)
                if latest['type'] in ('chi', 'pon'):
                    seen.add(latest['type'])
                    self.assertEqual(snapshot['hand_counts'][seat], 14 - 3 * len(snapshot['state']['melds'][seat]))
                    self.assertIsNone(snapshot['drawn_seat'])
                game.advance(snapshot['revision'])
            else:
                action = snapshot['actions'][human.choose({}, snapshot['actions'])]
                game.act(snapshot['revision'], action['id'])
        self.assertEqual(seen, {'chi', 'pon'})
