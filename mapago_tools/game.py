"""One human seat and three bots, independent of HTTP and the browser UI."""

import copy
import secrets
from importlib.metadata import version

from riichienv import ActionType, calculate_shanten
from riichienv.convert import tid_to_mjai

from mapago_tools.bots import create_bots
from mapago_tools.match import MAX_STEPS, SCHEMA, MatchEngine, digest, make_config
from mapago_tools.strategy import visible_counts

ACTION_NAMES = {
    int(ActionType.DISCARD): "타패", int(ActionType.CHI): "치",
    int(ActionType.PON): "퐁", int(ActionType.DAIMINKAN): "대명깡",
    int(ActionType.RON): "론", int(ActionType.RIICHI): "리치",
    int(ActionType.TSUMO): "쯔모 화료", int(ActionType.PASS): "패스",
    int(ActionType.ANKAN): "암깡", int(ActionType.KAKAN): "가깡",
    int(ActionType.KYUSHU_KYUHAI): "구종구패",
}


def tenpai_display(hand, actions, state=None):
    """Own hand shape only; readiness does not imply a legal win or riichi."""
    public = {'discards': [[], [], [], []], 'melds': [[], [], [], []], **(state or {}),
              'player_id': 0, 'hands': [hand, [], [], []]}
    remaining = visible_counts(public)

    def waits(rest):
        result = []
        for kind in range(34):
            available = next((tile for tile in range(kind * 4, kind * 4 + 4) if tile not in rest), None)
            if available is not None and calculate_shanten(rest + [available]) == -1:
                # Show the ordinary five; its count also includes unseen red copies.
                result.append({'tile': tid_to_mjai(kind * 4 + 1), 'remaining': remaining[kind]})
        return result

    previews, discard_waits = {}, {}
    for action in actions:
        if action['kind'] == int(ActionType.DISCARD):
            rest = list(hand)
            rest.remove(action['tile_id'])
            previews[str(action['tile_id'])] = calculate_shanten(rest) == 0
            if previews[str(action['tile_id'])]:
                discard_waits[str(action['tile_id'])] = waits(rest)
    current = calculate_shanten(hand) == 0 if len(hand) % 3 == 1 else None
    return {
        'current': current,
        'discards': previews,
        'waits': waits(list(hand)) if current else [],
        'discard_waits': discard_waits,
    }


class InvalidAction(ValueError):
    pass


class StaleAction(InvalidAction):
    pass


class HumanInput:
    index = None

    def choose(self, observation, legal):
        if self.index is None:
            raise InvalidAction("사용자 행동을 기다리고 있습니다.")
        index, self.index = self.index, None
        return index


def riichi_display(events):
    """Use the full current-round public ledger, including called-away tiles."""
    indices, counts = [None] * 4, [0] * 4
    declared, confirmed = [False] * 4, [False] * 4
    called = [[] for _ in range(4)]
    for item in events:
        event = item['event']
        kind, seat = event['type'], event.get('actor')
        if kind == 'reach':
            declared[seat] = True
        elif kind == 'dahai':
            if declared[seat] and indices[seat] is None:
                indices[seat] = counts[seat]
            counts[seat] += 1
        elif kind == 'reach_accepted':
            confirmed[seat] = True
        elif kind in ('chi', 'pon', 'daiminkan'):
            target = event['target']
            index = counts[target] - 1
            called[target].append(index)
            if indices[target] == index:
                indices[target] = None
    return {'riichi_discard_indices': indices, 'riichi_confirmed': confirmed,
            'called_discard_indices': called}


class GameSession:
    def __init__(self, rule="mjsoul", policy="random-legal", seed=None, paced=False,
                 mode="kyoku", rule_options=None):
        if type(paced) is not bool:
            raise InvalidAction("턴 진행 설정을 확인해 주세요.")
        self.paced = paced
        seed = secrets.randbits(64) if seed is None else seed
        config = make_config(seed=seed, mode=mode, rule=rule, names=[policy] * 4,
                             rule_options=rule_options)
        self.bots = create_bots(config["bots"])
        self.human = HumanInput()
        self.bots[0] = self.human
        config["bots"][0] = {"seat": 0, "name": "human", "version": "1"}
        self.engine = MatchEngine(config)
        self.revision = 0
        self.frames = []
        self.events = []
        self.archive = {
            "schema": SCHEMA, "visibility": "internal-only",
            "engine": {"name": "riichienv", "version": version("riichienv")},
            "config": config, "steps": [],
        }
        self.rule, self.policy = rule, policy
        self.mode = mode
        self.rule_options = copy.deepcopy(config.get('rule_options', {}))
        checkpoint, events = self._capture()
        self.archive["initial"] = {"checkpoint": checkpoint, "events": events}
        self._advance_bots()

    def _capture(self):
        checkpoint, events, frame = self.engine.capture(self.revision, viewer=0)
        self.frames.append(frame)
        self.events.extend(frame["events"])
        return checkpoint, events

    def _step(self):
        if self.revision >= MAX_STEPS:
            raise RuntimeError("대국 진행 한도를 초과했습니다.")
        batch = self.engine.choose(self.bots)
        self.engine.apply(batch)
        self.revision += 1
        checkpoint, events = self._capture()
        self.archive["steps"].append({
            "step": self.revision, "actions": batch,
            "checkpoint": checkpoint, "events": events,
        })

    def _advance_bots(self):
        while not self.engine.env.done() and 0 not in self.engine.active:
            if self.paced and any(
                # A reaction wait would reveal which hidden hand can call.
                # Resolve bot-only reactions immediately, including declined calls.
                any(int(a.action_type) not in (int(ActionType.PASS), int(ActionType.RON),
                                              int(ActionType.CHI), int(ActionType.PON),
                                              int(ActionType.DAIMINKAN))
                    for a in obs.legal_actions())
                for obs in self.engine.active.values()
            ):
                break
            self._step()
        if self.engine.env.done():
            self.archive["result"] = self.engine.result(
                self.revision, sum(len(step["actions"]) for step in self.archive["steps"]),
            )
            self.archive["sha256"] = digest({
                key: value for key, value in self.archive.items() if key != "sha256"
            })

    def act(self, revision, action_id):
        if type(revision) is not int or revision != self.revision:
            raise StaleAction("국면이 바뀌었습니다. 현재 화면에서 다시 선택해 주세요.")
        if self.engine.env.done() or 0 not in self.engine.active:
            raise InvalidAction("지금은 행동할 수 없습니다.")
        legal = self.engine.active[0].legal_actions()
        if type(action_id) is not int or action_id not in range(len(legal)):
            raise InvalidAction("선택할 수 없는 행동입니다.")
        self.human.index = action_id
        self._step()
        self._advance_bots()
        return self.snapshot()

    def advance(self, revision):
        if type(revision) is not int or revision != self.revision:
            raise StaleAction("국면이 바뀌었습니다. 현재 화면을 다시 확인해 주세요.")
        if not self.paced or self.engine.env.done() or 0 in self.engine.active:
            raise InvalidAction("지금은 AI 차례가 아닙니다.")
        self._step()
        self._advance_bots()
        return self.snapshot()

    def snapshot(self):
        done = self.engine.env.done()
        state = copy.deepcopy(self.frames[-1]["state"])
        actions = []
        if not done and 0 in self.engine.active:
            for index, action in enumerate(self.engine.active[0].legal_actions()):
                kind = int(action.action_type)
                has_tile = action.tile is not None and kind not in (
                    int(ActionType.PASS), int(ActionType.KYUSHU_KYUHAI),
                )
                tile = tid_to_mjai(action.tile) if has_tile else None
                consumed = [tid_to_mjai(t) for t in action.consume_tiles]
                actions.append({
                    "id": index, "kind": kind, "label": ACTION_NAMES[kind],
                    "tile_id": action.tile if tile else None, "tile": tile,
                    "consumed": consumed,
                })
        state.pop("legal_actions")  # Only send the action choices above.
        start_index = next(i for i in range(len(self.events) - 1, -1, -1)
                           if self.events[i]['event']['type'] == 'start_kyoku')
        round_events = self.events[start_index:]
        start = round_events[0]['event']
        previous_round = None
        previous_start = next((item['event'] for item in reversed(self.events[:start_index])
                               if item['event']['type'] == 'start_kyoku'), None)
        if previous_start is not None:
            previous_round = {
                'round': {key: previous_start[key] for key in ('bakaze', 'kyoku', 'honba', 'oya')},
                'scores': start['scores'],
                'deltas': [new - old for new, old in zip(start['scores'], previous_start['scores'])],
                'outcome': next(item['event']['type'] for item in reversed(self.events[:start_index])
                                if item['event']['type'] in ('hora', 'ryukyoku')),
            }
        last = self.events[-1]["event"]
        thinking = not done and 0 not in self.engine.active
        drawn_seat = next((seat for seat, obs in self.engine.active.items()
                           if any(int(a.action_type) == int(ActionType.DISCARD)
                                  for a in obs.legal_actions())
                           and next((item["event"]["type"] for item in reversed(round_events)
                                     if item["event"].get("actor") == seat
                                     and item["event"]["type"] in
                                     ("tsumo", "dahai", "chi", "pon", "ankan", "kakan", "daiminkan")), None)
                           == "tsumo"), None)
        return {
            **riichi_display(round_events),
            "revision": self.revision,
            "status": "finished" if done else "thinking" if thinking else "waiting",
            "thinking_seat": next(iter(self.engine.active), None) if thinking else None,
            "drawn_seat": drawn_seat,
            # Tile counts are public; tile identities remain masked in state.hands.
            # A call also creates a discard turn, without a new draw event.
            "hand_counts": [len(hand) for hand in self.engine.env.hands],
            "discard_kinds": [[item["event"].get("tsumogiri", False) for item in round_events
                               if item["event"]["type"] == "dahai" and item["event"]["actor"] == seat]
                              for seat in range(4)],
            "viewer": 0, "rule": self.rule, "bot_policy": self.policy,
            "mode": self.mode, "rule_options": copy.deepcopy(self.rule_options),
            "state": state, "actions": actions,
            "tenpai": tenpai_display(state['hands'][0], actions, state) if not done else None,
            "round": {**{key: start[key] for key in ("bakaze", "kyoku", "honba", "oya")},
                      'seq': round_events[0]['seq']},
            'previous_round': copy.deepcopy(previous_round),
            "remaining": max(0, len(self.engine.env.wall) - 14),
            "events": copy.deepcopy(round_events[-80:]),
            "last_event": copy.deepcopy(last),
            "result": copy.deepcopy(self.archive.get("result")),
        }

    def seat_replay(self):
        if not self.engine.env.done():
            raise InvalidAction("한 국이 끝난 뒤 기록을 내려받을 수 있습니다.")
        return {
            "schema": "mapago.seat-replay.v1", "viewer": 0,
            "engine": copy.deepcopy(self.archive["engine"]),
            "mode": self.mode, "rule": self.rule,
            "rule_options": copy.deepcopy(self.rule_options),
            "result": copy.deepcopy(self.archive["result"]),
            "frames": copy.deepcopy(self.frames),
        }
