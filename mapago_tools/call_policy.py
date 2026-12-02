"""Shared deterministic calls; frozen base policies still select closed discards.

Shanten and visible effective copies are shape estimates, not win probabilities.
Only private own tiles and public melds, rivers, winds and riichi are inspected.
"""

import json
from functools import lru_cache

from riichienv import (ActionType, Conditions, HandEvaluator, Meld, MeldType,
                       calculate_shanten)

from mapago_tools.strategy import _risk, tile_type, visible_counts

CALLS = (ActionType.CHI, ActionType.PON, ActionType.DAIMINKAN,
         ActionType.ANKAN, ActionType.KAKAN)
KANS = (ActionType.DAIMINKAN, ActionType.ANKAN, ActionType.KAKAN)
MELD_TYPES = {int(m): m for m in (MeldType.Chi, MeldType.Pon, MeldType.Daiminkan,
                                 MeldType.Ankan, MeldType.Kakan)}
CALL_MELDS = dict(zip(CALLS, (MeldType.Chi, MeldType.Pon, MeldType.Daiminkan,
                            MeldType.Ankan, MeldType.Kakan)))


@lru_cache(maxsize=65536)
def _shape(hand):
    return calculate_shanten(list(hand))


def _shanten(hand):
    return _shape(tuple(sorted(hand)))


def _simple(kind):
    return kind < 27 and kind % 9 not in (0, 8)


def _route(hand, melds, observation):
    """Require a secured value triplet or a short, explicit open-yaku route."""
    seat = observation['player_id']
    yakuhai = {31, 32, 33, 27 + observation.get('round_wind', 0),
               27 + (seat - observation.get('oya', 0)) % 4}
    groups = [[tile_type(t) for t in m['tiles']] for m in melds]
    if any(len(set(g)) == 1 and g[0] in yakuhai for g in groups):
        return 'yakuhai'
    if any(sum(tile_type(t) == k for t in hand) >= 3 for k in yakuhai):
        return 'yakuhai'
    if all(_simple(k) for g in groups for k in g):
        if sum(not _simple(tile_type(t)) for t in hand) <= 2:
            return 'tanyao'
    for suit in range(3):
        if all(k >= 27 or k // 9 == suit for g in groups for k in g):
            if sum(tile_type(t) < 27 and tile_type(t) // 9 != suit
                   for t in hand) <= 2:
                return 'honitsu'
    return None


def _winning_waits(hand, melds, observation, visible):
    native = [Meld(MELD_TYPES[m['type']], m['tiles'], m['opened']) for m in melds]
    evaluator = HandEvaluator(hand, native)
    seat = observation['player_id']
    conditions = Conditions(player_wind=(seat - observation.get('oya', 0)) % 4,
                            round_wind=observation.get('round_wind', 0))
    waits = []
    used = set(hand) | {t for m in melds for t in m['tiles']}
    for kind in range(34):
        if visible[kind] and _shanten(hand + [kind * 4]) < 0:
            tile = next((t for t in range(kind * 4, kind * 4 + 4) if t not in used), None)
            if tile is not None and evaluator.calc(tile, conditions=conditions).is_win:
                waits.append(kind)
    return waits


def _quality(hand, melds, observation, visible):
    shanten = _shanten(hand)
    opened = any(m['opened'] for m in melds)
    route = _route(hand, melds, observation) if opened else 'closed'
    if opened and shanten == 0:
        effective = _winning_waits(hand, melds, observation, visible)
        if not effective:
            return None  # Shape tenpai without a legal yaku is not ready.
        route = route or 'completed_yaku'
    else:
        if opened and route is None:
            return None
        effective = [k for k, left in enumerate(visible)
                     if left and _shanten(hand + [k * 4]) < shanten]
    return (shanten, -sum(visible[k] for k in effective)), route


def _best_discard(hand, melds, observation, visible, candidates):
    best = None
    # Only minimum-shanten candidates need a 34-kind effective-tile scan.
    shaped = []
    for tile in candidates:
        rest = list(hand)
        rest.remove(tile)
        shaped.append((_shanten(rest), tile, rest))
    for shanten, tile, rest in sorted(shaped):
        if best is not None and shanten > best[0][0]:
            break
        quality = _quality(rest, melds, observation, visible)
        if quality is None:
            continue
        rank, route = quality
        rank = (*rank, _risk(tile, observation['player_id'], observation), tile)
        if best is None or rank < best[0]:
            best = rank, tile, route
    return best


def _simulate(action, hand, melds):
    rest = list(hand)
    prospective = [dict(m, tiles=list(m['tiles'])) for m in melds]
    kind = action.action_type
    if kind == ActionType.KAKAN:
        # Native consume_tiles are the old public pon, NOT private hand tiles.
        rest.remove(action.tile)
        matching = next(m for m in prospective
                        if m['type'] == int(MeldType.Pon)
                        and tile_type(m['tiles'][0]) == tile_type(action.tile))
        matching['tiles'].append(action.tile)
        matching['type'] = int(MeldType.Kakan)
    else:
        for tile in action.consume_tiles:
            rest.remove(tile)
        tiles = list(action.consume_tiles)
        if kind != ActionType.ANKAN:
            tiles.append(action.tile)
        prospective.append({'type': int(CALL_MELDS[kind]), 'tiles': tiles,
                            'opened': kind != ActionType.ANKAN})
    return rest, prospective


def _followup_tiles(action, hand):
    forbidden = {tile_type(action.tile)}
    if action.action_type == ActionType.CHI:
        group = sorted([tile_type(action.tile)] + [tile_type(t) for t in action.consume_tiles])
        if tile_type(action.tile) == group[0] and group[-1] % 9 < 8:
            forbidden.add(group[-1] + 1)
        if tile_type(action.tile) == group[-1] and group[0] % 9 > 0:
            forbidden.add(group[0] - 1)
    return [t for t in hand if tile_type(t) not in forbidden]


def _accepted_call(pending, observation):
    """A request becomes a followup only after its matching public declaration."""
    if not isinstance(pending, dict):
        return False
    latest = None
    for item in observation.get('events', []):
        event = item.get('event', item)
        if (event.get('actor') == observation['player_id']
                or event.get('type') in ('start_kyoku', 'end_kyoku', 'hora', 'ryukyoku')):
            latest = event
    return (latest is not None and latest.get('actor') == observation['player_id']
            and latest.get('type') == pending['type']
            and latest.get('pai') == pending['pai']
            and sorted(latest.get('consumed', [])) == sorted(pending['consumed']))


class CallAwareBot:
    def __init__(self, base, name, version):
        self.base, self.name, self.policy = base, name, version
        self.last_decision = None
        self._pending = None

    def choose(self, observation, legal_actions):
        if not legal_actions:
            raise ValueError('No legal action available')
        for win in (ActionType.TSUMO, ActionType.RON):
            for i, action in enumerate(legal_actions):
                if action.action_type == win:
                    self.last_decision = {'policy': self.policy, 'reason': 'legal_win'}
                    return i
        selected = self.base.choose(observation, legal_actions)
        hand = list(observation['hands'][observation['player_id']])
        melds = observation['melds'][observation['player_id']]
        discards = [(i, a.tile) for i, a in enumerate(legal_actions)
                    if a.action_type == ActionType.DISCARD]
        calls = [(i, a) for i, a in enumerate(legal_actions) if a.action_type in CALLS]
        visible = visible_counts(observation)
        override = None
        needs_followup = _accepted_call(self._pending, observation)
        self._pending = None  # Lost claims and round changes cannot survive another choice.
        opened = any(m['opened'] for m in melds)
        base_valid = True
        if opened and discards and legal_actions[selected].action_type == ActionType.DISCARD:
            rest = list(hand)
            rest.remove(legal_actions[selected].tile)
            base_valid = (_quality(rest, melds, observation, visible) is not None
                          if _shanten(rest) == 0 else _route(rest, melds, observation) is not None)
        # A pending discard is advisory; always rank only actual legal discards.
        if discards and (needs_followup or not base_valid):
            best = _best_discard(hand, melds, observation, visible, [t for _, t in discards])
            self._pending = None
            if best is not None:
                selected = next(i for i, t in discards if t == best[1])
                override = {'reason': 'post_call_legal_discard' if needs_followup else 'preserve_yaku_route',
                            'shanten': best[0][0], 'visible_ukeire': -best[0][1],
                            'yaku_route': best[2]}
        if legal_actions[selected].action_type != ActionType.RIICHI and calls:
            baseline = (_best_discard(hand, melds, observation, visible, [t for _, t in discards])
                        if discards else None)
            quality = _quality(hand, melds, observation, visible) if not discards else None
            before = baseline[0][:2] if baseline else quality[0] if quality else (_shanten(hand), 0)
            ranked = []
            threats = any(active and p != observation['player_id']
                          for p, active in enumerate(observation['riichi_declared']))
            for i, action in calls:
                if threats or (observation['riichi_declared'][observation['player_id']]
                               and action.action_type != ActionType.ANKAN):
                    continue
                rest, prospective = _simulate(action, hand, melds)
                if action.action_type in KANS:
                    q = _quality(rest, prospective, observation, visible)
                    if q is None or q[0][0] > before[0]:
                        continue
                    rank, route = q
                    tile = None  # Rinshan draw precedes the next legal discard.
                else:
                    best = _best_discard(rest, prospective, observation, visible,
                                         _followup_tiles(action, rest))
                    if best is None or best[0][:2] >= before:
                        continue
                    rank, tile, route = best
                ranked.append((rank[:2], i, tile, route))
            if ranked:
                rank, selected, _, route = min(ranked)
                if legal_actions[selected].action_type in (ActionType.CHI, ActionType.PON):
                    self._pending = json.loads(legal_actions[selected].to_mjai())
                self.last_decision = {'policy': self.policy, 'reason': 'call_shape_yaku',
                                      'shanten': rank[0], 'visible_ukeire': -rank[1],
                                      'yaku_route': route}
                return selected
        self.last_decision = {**(self.base.last_decision or {}), 'policy': self.policy}
        if override is not None:
            self.last_decision = {'policy': self.policy, **override}
        return selected
