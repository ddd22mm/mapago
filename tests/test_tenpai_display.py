import unittest

from riichienv import parse_hand

from mapago_tools.game import GameSession, tenpai_display


class TenpaiDisplayTests(unittest.TestCase):
    def display(self, notation, discards=()):
        hand = list(parse_hand(notation)[0])
        return tenpai_display(hand, [{'kind': 0, 'tile_id': hand[i]} for i in discards])

    def test_waiting_hand_shapes_and_open_hand(self):
        for hand, ready in [('123m123p123s1112z', True),
                            ('123m123p123s1123z', False),
                            ('123p123s1112z', True),
                            ('19m19p19s1234567z', True),
                            ('112233m445566p7s', True)]:
            with self.subTest(hand=hand):
                self.assertEqual(self.display(hand)['current'], ready)
                self.assertEqual(self.display(hand)['discards'], {})

    def test_discard_preview_uses_selected_tile(self):
        hand = list(parse_hand('123m123p123s11123z')[0])
        display = tenpai_display(hand, [{'kind': 0, 'tile_id': hand[-1]},
                                       {'kind': 0, 'tile_id': hand[0]}])
        self.assertIsNone(display['current'])
        self.assertEqual(display['discards'], {str(hand[-1]): True, str(hand[0]): False})

    def test_snapshot_contains_only_own_tenpai_information(self):
        snapshot = GameSession(seed=42, paced=True).snapshot()
        hand = snapshot['state']['hands'][0]
        self.assertEqual(snapshot['tenpai'], tenpai_display(hand, snapshot['actions'], snapshot['state']))
        self.assertEqual(snapshot['state']['hands'][1:], [[], [], []])

    def test_waits_use_only_visible_tiles_and_deduplicate_called_discard(self):
        hand = list(parse_hand('123m123p123s1112z')[0])
        state = {'hands': [hand, [115], [], []], 'discards': [[], [113], [], []],
                 'melds': [[], [{'tiles': [113, 114, 115]}], [], []], 'dora_indicators': []}
        display = tenpai_display(hand, [], state)
        self.assertEqual(display['waits'], [{'tile': 'S', 'remaining': 0}])
        state['melds'] = [[], [], [], []]
        state['dora_indicators'] = [114]
        self.assertEqual(tenpai_display(hand, [], state)['waits'], [{'tile': 'S', 'remaining': 1}])
        state['hands'][1] = [115, 116, 117]
        self.assertEqual(tenpai_display(hand, [], state)['waits'], [{'tile': 'S', 'remaining': 1}])

    def test_discard_stays_visible_in_preview_count(self):
        hand = list(parse_hand('123m123p123s11122z')[0])
        tile = hand[-1]
        display = tenpai_display(hand, [{'kind': 0, 'tile_id': tile}])
        self.assertEqual(display['discard_waits'][str(tile)], [{'tile': 'S', 'remaining': 2}])

    def test_open_hand_wait_and_no_waits_for_non_tenpai(self):
        self.assertEqual(self.display('123p123s1112z')['waits'], [{'tile': 'S', 'remaining': 3}])
        self.assertEqual(self.display('123m123p123s1123z')['waits'], [])


if __name__ == '__main__':
    unittest.main()
