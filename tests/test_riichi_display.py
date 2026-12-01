import unittest

from riichienv import ActionType, Meld, MeldType, Phase, RiichiEnv, parse_hand

from mapago_tools.game import GameSession, riichi_display
from mapago_tools.bots import LegalBot


class RiichiTests(unittest.TestCase):
    def test_called_declaration_moves_sideways_marker_to_next_discard(self):
        events = [{'event': e} for e in (
            {'type': 'dahai', 'actor': 0},
            {'type': 'reach', 'actor': 0},
            {'type': 'dahai', 'actor': 0},
            {'type': 'reach_accepted', 'actor': 0},
            {'type': 'pon', 'actor': 1, 'target': 0},
        )]
        display = riichi_display(events)
        self.assertEqual(display['called_discard_indices'][0], [1])
        self.assertIsNone(display['riichi_discard_indices'][0])
        self.assertTrue(display['riichi_confirmed'][0])
        events.append({'event': {'type': 'dahai', 'actor': 0}})
        self.assertEqual(riichi_display(events)['riichi_discard_indices'][0], 2)

    def test_unaccepted_declaration_has_no_deposit_and_new_round_resets(self):
        display = riichi_display([{'event': e} for e in (
            {'type': 'reach', 'actor': 2}, {'type': 'dahai', 'actor': 2},
            {'type': 'hora', 'actor': 0, 'target': 2},
        )])
        self.assertEqual(display['riichi_discard_indices'][2], 0)
        self.assertFalse(display['riichi_confirmed'][2])
        display = riichi_display([{'event': {'type': 'start_kyoku'}}])
        self.assertEqual(display['riichi_discard_indices'], [None] * 4)
        self.assertEqual(display['riichi_confirmed'], [False] * 4)

    def test_closed_kan_keeps_riichi_legal_but_open_kan_does_not(self):
        for opened in (False, True):
            env = RiichiEnv(seed=42)
            env.reset()
            env.hands = [list(parse_hand('234456p67899s')[0]), [], [], []]
            env.melds = [[Meld(MeldType.Daiminkan if opened else MeldType.Ankan,
                               [0, 1, 2, 3], opened, 1 if opened else 0, 0)], [], [], []]
            env.current_player = 0
            env.is_first_turn = False
            env.turn_count = 8
            env.phase = Phase.WaitAct
            kinds = {a.action_type for a in env._get_legal_actions(0)}
            self.assertEqual(ActionType.RIICHI in kinds, not opened)

    def test_riichi_declaration_discard_and_deposit_are_distinct(self):
        game = GameSession(seed=948, paced=True)
        human = LegalBot('random-legal', 948 ^ 1)
        while game.snapshot()['status'] != 'finished':
            s = game.snapshot()
            if s['status'] == 'thinking':
                game.advance(s['revision'])
                continue
            declaration = next((a for a in s['actions'] if a['kind'] == int(ActionType.RIICHI)), None)
            if declaration:
                score = s['state']['scores'][0]
                before = len(s['state']['discards'][0])
                s = game.act(s['revision'], declaration['id'])
                self.assertIsNone(s['riichi_discard_indices'][0])
                self.assertFalse(s['riichi_confirmed'][0])
                self.assertEqual(s['state']['scores'][0], score)
                discard = next(a for a in s['actions'] if a['kind'] == int(ActionType.DISCARD))
                s = game.act(s['revision'], discard['id'])
                self.assertEqual(s['riichi_discard_indices'][0], before)
                self.assertTrue(s['riichi_confirmed'][0])
                self.assertEqual(s['state']['scores'][0], score - 1000)
                return
            game.act(s['revision'], s['actions'][human.choose({}, s['actions'])]['id'])
        self.fail('Expected the fixed riichi fixture to reach a declaration')
