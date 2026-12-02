import copy
import unittest

from riichienv import Action, ActionType, Meld, MeldType, Phase, RiichiEnv

from mapago_tools.call_policy import CallAwareBot, _winning_waits
from mapago_tools.strategy import visible_counts


def tiles(kinds):
    counts = {}
    result = []
    for kind in kinds:
        result.append(kind * 4 + counts.get(kind, 0))
        counts[kind] = counts.get(kind, 0) + 1
    return result


class Base:
    last_decision = None

    def choose(self, observation, actions):
        self.last_decision = {"reason": "base"}
        return next((i for i, a in enumerate(actions)
                     if a.action_type in (ActionType.PASS, ActionType.RIICHI)), 0)


def fixture(kinds, called=None, melds=None):
    env = RiichiEnv(seed=23)
    env.reset()
    hand = tiles(kinds)
    env.hands = [hand, [], [], [called] if called is not None else []]
    env.melds = [melds or [], [], [], []]
    env.current_player = 3 if called is not None else 0
    env.active_players = [env.current_player]
    env.phase = Phase.WaitAct
    env.needs_tsumo = False
    if called is not None:
        observations = env.step({3: Action(ActionType.DISCARD, called)})
    else:
        observations = env.get_observations([0])
    obs = observations[0]
    data = obs.to_dict()
    data['melds'] = [[{'type': int(m.meld_type), 'tiles': list(m.tiles),
                       'opened': m.opened, 'from_who': m.from_who}
                      for m in ms] for ms in data['melds']]
    return env, data, obs.legal_actions()


class CallPolicyTests(unittest.TestCase):
    def bot(self):
        return CallAwareBot(Base(), 'test-calls', 'test-calls-v1')

    def check_call(self, kinds, expected, called=None, melds=None):
        env, obs, actions = fixture(kinds, called, melds)
        self.assertIn(expected, [a.action_type for a in actions])
        bot = self.bot()
        index = bot.choose(obs, actions)
        self.assertEqual(actions[index].action_type, expected, bot.last_decision)
        env.step({0: actions[index]})
        return env, bot

    def test_chi_and_actual_kuikae_followup(self):
        env, bot = self.check_call([2, 3, 11, 12, 13, 21, 22, 23,
                                    14, 14, 19, 20, 17], ActionType.CHI, 4)
        obs = env.get_observations([0])[0]
        data = obs.to_dict()
        data['melds'] = [[{'type': int(m.meld_type), 'tiles': list(m.tiles),
                           'opened': m.opened} for m in ms] for ms in data['melds']]
        actions = obs.legal_actions()
        chosen = actions[bot.choose(data, actions)]
        self.assertEqual(chosen.action_type, ActionType.DISCARD)
        self.assertEqual(chosen.tile // 4, 17)
        env.step({0: chosen})

    def test_pon_yakuhai(self):
        self.check_call([31, 31, 2, 3, 4, 11, 12, 13, 21, 22, 23, 27, 29],
                        ActionType.PON, 126)

    def test_daiminkan(self):
        self.check_call([31, 31, 31, 2, 3, 4, 11, 12, 13, 21, 22, 23, 27],
                        ActionType.DAIMINKAN, 127)

    def test_ankan(self):
        self.check_call([31, 31, 31, 31, 2, 3, 4, 11, 12, 13, 21, 22, 24, 27],
                        ActionType.ANKAN)

    def test_kakan_consumes_added_hand_tile_only(self):
        self.check_call([31, 2, 3, 4, 11, 12, 13, 21, 22, 23, 27],
                        ActionType.KAKAN,
                        melds=[Meld(MeldType.Pon, [125, 126, 127], True)])

    def test_declines_no_yaku_open_tenpai(self):
        _, obs, actions = fixture([0, 1, 10, 11, 12, 21, 22, 23, 27, 27, 24, 25, 30], 8)
        self.assertIn(ActionType.CHI, [a.action_type for a in actions])
        self.assertEqual(actions[self.bot().choose(obs, actions)].action_type, ActionType.PASS)

    def test_kan_declined_against_public_riichi(self):
        _, obs, actions = fixture([31, 31, 31, 31, 2, 3, 4, 11, 12, 13, 21, 22, 23, 27])
        obs['riichi_declared'][1] = True
        self.assertNotEqual(actions[self.bot().choose(obs, actions)].action_type, ActionType.ANKAN)

    def test_declines_call_breaking_existing_tenpai(self):
        _, obs, actions = fixture([31, 31, 31, 1, 2, 3, 10, 11, 12, 20, 21, 27, 27], 14)
        self.assertIn(ActionType.CHI, [a.action_type for a in actions])
        self.assertEqual(actions[self.bot().choose(obs, actions)].action_type, ActionType.PASS)

    def test_unavailable_pending_discard_is_recomputed_from_legal_list(self):
        _, obs, actions = fixture([31, 31, 31, 2, 3, 4, 11, 12, 13, 21, 22, 23, 27])
        bot = self.bot()
        bot._pending = 135
        legal = [Action(ActionType.DISCARD, obs['hands'][0][0])]
        self.assertEqual(bot.choose(obs, legal), 0)

    def test_open_kan_tenpai_keeps_actual_yaku_waits(self):
        for kans, hand in (
            ([Meld(MeldType.Daiminkan, [124, 125, 126, 127], True)],
             [2, 3, 4, 11, 12, 13, 21, 22, 23, 27]),
            ([Meld(MeldType.Daiminkan, [124, 125, 126, 127], True),
              Meld(MeldType.Ankan, [128, 129, 130, 131], False)],
             [2, 3, 4, 11, 12, 13, 27]),
        ):
            _, obs, _ = fixture(hand, melds=kans)
            self.assertEqual(_winning_waits(obs['hands'][0], obs['melds'][0], obs,
                                            visible_counts(obs)), [27])

    def test_learned_open_discard_preserved_when_yaku_route_remains(self):
        _, obs, _ = fixture([2, 3, 4, 11, 12, 13, 21, 22, 23, 27, 29],
                            melds=[Meld(MeldType.Pon, [124, 125, 126], True)])
        actions = [Action(ActionType.DISCARD, 8), Action(ActionType.DISCARD, 116)]
        self.assertEqual(self.bot().choose(obs, actions), 0)

    def test_hidden_hand_invariance_and_win_priority(self):
        _, obs, actions = fixture([31, 31, 2, 3, 4, 11, 12, 13, 21, 22, 23, 27, 29], 126)
        changed = copy.deepcopy(obs)
        changed['hands'][1:] = [[135] * 13, [0] * 13, [44] * 13]
        self.assertEqual(self.bot().choose(obs, actions), self.bot().choose(changed, actions))
        for kind in (ActionType.RON, ActionType.TSUMO):
            winning = actions + [Action(kind)]
            self.assertEqual(self.bot().choose(obs, winning), len(winning) - 1)

    def test_base_fallback_and_riichi_preserved(self):
        _, obs, _ = fixture([31, 31, 0, 4, 8, 9, 10, 11, 18, 19, 20, 27, 29])
        actions = [Action(ActionType.DISCARD, obs['hands'][0][0]), Action(ActionType.RIICHI)]
        bot = self.bot()
        self.assertEqual(bot.choose(obs, actions), 1)
        self.assertEqual(bot.last_decision['policy'], 'test-calls-v1')


if __name__ == '__main__':
    unittest.main()
