"""Small rule boundary fixtures; this is not a complete certification of the engine."""

import random
import unittest
from collections import Counter

from riichienv import Action, ActionType, Conditions, HandEvaluator, Meld, MeldType, Phase, RiichiEnv, parse_hand

try:
    from mahjong.agari import Agari
except ImportError:
    Agari = None


# Ordinary south-seat turns in an east round; no first-turn or riichi bonuses.
# The incomplete fixtures are examples, not a reconstruction of the user's '334'.
CASES = (
    ('standard', '123m123p123s777z11z', None, True, True),
    ('seven_pairs', '1122m3344p5566s77z', None, True, True),
    ('kokushi', '19m19p19s12345677z', None, True, True),
    ('incomplete_groups', '123m123p1234s1111z', None, False, False),
    ('missing_pair', '123m123p123s12345z', None, False, False),
    ('no_yaku_ron_but_closed_tsumo', '123456m789p22s333z', None, False, True),
    ('open_yakuhai', '123m123p77s555z', '123s', True, True),
    ('open_no_yaku', '456m789p22s333z', '123m', False, False),
)


def fixture(standing, opened):
    tiles = list(parse_hand(standing)[0])
    open_tiles = list(parse_hand(opened)[0]) if opened else []
    melds = [Meld(MeldType.Chi, open_tiles, True, 2, open_tiles[0])] if opened else []
    return tiles, melds


class WinRuleTests(unittest.TestCase):
    def test_payments_match_independently_checked_non_yakuman_fixtures(self):
        cases = (
            ('123m123p123s777z11z', None, (5, 50, 8000), (6, 40, 6000, 3000), (5, 50, 12000), (6, 40, 0, 6000)),
            ('1122m3344p5566s77z', None, (2, 25, 1600), (3, 25, 1600, 800), (2, 25, 2400), (3, 25, 0, 1600)),
            ('123m123p77s555z', '123s', (2, 30, 2000), (2, 30, 1000, 500), (2, 30, 2900), (2, 30, 0, 1000)),
        )
        for standing, opened, child_ron, child_tsumo, dealer_ron, dealer_tsumo in cases:
            tiles, melds = fixture(standing, opened)
            for dealer, tsumo, expected in ((False, False, child_ron), (False, True, child_tsumo),
                                           (True, False, dealer_ron), (True, True, dealer_tsumo)):
                with self.subTest(hand=standing, dealer=dealer, tsumo=tsumo):
                    result = HandEvaluator(tiles, melds).calc(tiles[-1], [],
                        Conditions(tsumo=tsumo, player_wind=0 if dealer else 1, round_wind=0,
                                   tsumo_first_turn=False, honba=0, riichi_sticks=0))
                    payments = (result.tsumo_agari_oya, result.tsumo_agari_ko) if tsumo else (result.ron_agari,)
                    self.assertEqual((result.han, result.fu, *payments), expected)

    def test_discard_furiten_blocks_ron(self):
        tiles, _ = fixture('123m123p123s777z11z', None)
        for furiten in (False, True):
            env = RiichiEnv(seed=1)
            env.reset()
            env.oya = 0
            env.is_first_turn = False
            env.turn_count = 8
            env.current_player = 2
            env.hands = [[], tiles[:-1], [tiles[-1]], []]
            if furiten:
                rivers = env.discards
                rivers[1] = [tiles[-1] // 4 * 4 + 3]
                env.discards = rivers
            env.phase = Phase.WaitAct
            env.step({2: Action(ActionType.DISCARD, tile=tiles[-1], actor=2)})
            self.assertEqual(any(a.action_type == ActionType.RON for a in env._get_legal_actions(1)), not furiten)

    def test_evaluator_rejects_incomplete_and_no_yaku_hands(self):
        for name, standing, opened, ron, tsumo in CASES:
            tiles, melds = fixture(standing, opened)
            for is_tsumo, expected in ((False, ron), (True, tsumo)):
                with self.subTest(case=name, tsumo=is_tsumo):
                    result = HandEvaluator(tiles, melds).calc(tiles[-1], [],
                        Conditions(tsumo=is_tsumo, player_wind=1, round_wind=0, tsumo_first_turn=False))
                    self.assertEqual(result.is_win, expected)

    def test_dora_does_not_replace_a_yaku(self):
        for standing, opened in (('123456m789p22s333z', None), ('456m789p22s333z', '123m')):
            tiles, melds = fixture(standing, opened)
            result = HandEvaluator(tiles, melds).calc(tiles[-1], [112],
                Conditions(tsumo=False, player_wind=1, round_wind=0, tsumo_first_turn=False))
            self.assertTrue(result.has_win_shape)
            self.assertGreater(result.han, 0)
            self.assertFalse(result.is_win)

    def test_engine_only_offers_ron_or_tsumo_for_legal_wins(self):
        for name, standing, opened, ron, tsumo in CASES:
            tiles, melds = fixture(standing, opened)
            for is_tsumo, expected in ((False, ron), (True, tsumo)):
                with self.subTest(case=name, tsumo=is_tsumo):
                    # Synthetic decision states isolate win gating, not wall/deal generation.
                    env = RiichiEnv(seed=1)
                    env.reset()
                    env.oya = 0
                    env.current_player = 1 if is_tsumo else 2
                    env.is_first_turn = False
                    env.is_rinshan_flag = False
                    env.turn_count = 8
                    env.hands = [[], tiles if is_tsumo else tiles[:-1], [] if is_tsumo else [tiles[-1]], []]
                    env.melds = [[], melds, [], []]
                    env.drawn_tile = tiles[-1] if is_tsumo else None
                    env.phase = Phase.WaitAct
                    if not is_tsumo:
                        env.step({2: Action(ActionType.DISCARD, tile=tiles[-1], actor=2)})
                    kinds = {a.action_type for a in env._get_legal_actions(1)}
                    self.assertEqual((ActionType.TSUMO if is_tsumo else ActionType.RON) in kinds, expected)

    @unittest.skipIf(Agari is None, 'research group required for independent shape comparison')
    def test_closed_shapes_match_independent_agari_for_seeded_generated_hands(self):
        rng = random.Random(20261201)
        compared = 0
        while compared < 200:
            kinds = [rng.randrange(34)] * 2
            for _ in range(4):
                if rng.randrange(2):
                    kinds.extend([rng.randrange(34)] * 3)
                else:
                    start = rng.randrange(3) * 9 + rng.randrange(7)
                    kinds.extend((start, start + 1, start + 2))
            if max(Counter(kinds).values()) > 4:
                continue
            for changed in (False, True):
                candidate = list(kinds)
                if changed:
                    candidate[rng.randrange(14)] = rng.randrange(34)
                counter = Counter(candidate)
                if max(counter.values()) > 4:
                    continue
                tiles = [kind * 4 + copy for kind, count in sorted(counter.items()) for copy in range(count)]
                counts = [counter[kind] for kind in range(34)]
                expected = Agari().is_agari(counts)
                result = HandEvaluator(tiles).calc(tiles[-1], [],
                    Conditions(tsumo=False, player_wind=1, round_wind=0, tsumo_first_turn=False))
                self.assertEqual(result.has_win_shape, expected, (candidate, changed))
            compared += 1
