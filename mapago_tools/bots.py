"""Small legal-action policies for engine integration, not measured AI strength."""

import random

from mapago_tools.strategy import POLICY_VERSION, RuleBasedBot
from mapago_tools.mjsoul_model import (MODEL_PATH, TENHOU_MODEL_PATH,
                                       POLICY_VERSION as MJSOUL_POLICY_VERSION,
                                       TENHOU_POLICY_VERSION, MIXED_POLICY_VERSION,
                                       ImitationBot, MixedImitationBot)


class LegalBot:
    def __init__(self, name, seed):
        if name not in ("first-legal", "random-legal"):
            raise ValueError("Unknown bot policy")
        self.name = name
        self.rng = random.Random(seed)

    def choose(self, observation, legal_actions):
        """Return an index into the supplied legal actions; never receive an env."""
        if not legal_actions:
            raise ValueError("No legal action available")
        return 0 if self.name == "first-legal" else self.rng.randrange(len(legal_actions))


def bot_configs(names, seed):
    if len(names) != 4:
        raise ValueError("Exactly four bot policies required")
    configs = []
    for seat, name in enumerate(names):
        if not isinstance(name, str):
            raise ValueError('Unknown bot policy')
        if name.endswith('-calls') and name[:-6] in (
                'rule-based', 'mjsoul-imitation', 'tenhou-imitation', 'mixed-imitation'):
            base = bot_configs([name[:-6]] * 4, seed)[seat]
            configs.append({**base, 'name': name, 'version': name + '-v1',
                            'settings': {**base.get('settings', {}),
                                         'base_policy_version': base['version'],
                                         'call_policy': 'shanten-yaku-v1'}})
            continue
        if name not in ("first-legal", "random-legal", "rule-based", "mjsoul-imitation", "tenhou-imitation", "mixed-imitation"):
            raise ValueError("Unknown bot policy")
        version = (POLICY_VERSION if name == "rule-based" else
                   MJSOUL_POLICY_VERSION if name == "mjsoul-imitation" else
                   TENHOU_POLICY_VERSION if name == "tenhou-imitation" else
                   MIXED_POLICY_VERSION if name == "mixed-imitation" else "1")
        configs.append({"seat": seat, "name": name,
                        "version": version,
                        "seed": seed ^ (seat + 1),
                        **({"settings": {"ranking": ["shanten", "visible_ukeire", "riichi_tenpai", "riichi_safety", "dora", "tile_id"]}}
                           if name == "rule-based" else {}),
                        **({"settings": {"model_path": str(MODEL_PATH)}}
                           if name == "mjsoul-imitation" else
                           {"settings": {"model_path": str(TENHOU_MODEL_PATH)}} if name == "tenhou-imitation" else
                           {"settings": {"tenhou_model_path": str(TENHOU_MODEL_PATH),
                                         "mjsoul_model_path": str(MODEL_PATH), "tenhou_weight": 0.8}}
                           if name == "mixed-imitation" else {})})
    return configs


def create_bots(configs):
    bots = []
    for config in configs:
        if config['name'].endswith('-calls'):
            from mapago_tools.call_policy import CallAwareBot
            base_name = config['name'][:-6]
            expected = bot_configs([base_name] * 4, config['seed'])[0]['version']
            if (config['version'] != config['name'] + '-v1'
                    or config['settings'].get('base_policy_version') != expected
                    or config['settings'].get('call_policy') != 'shanten-yaku-v1'):
                raise ValueError('Call policy or base policy version mismatch')
            base_config = {**config, 'name': base_name, 'version': expected}
            base = create_bots([base_config])[0]
            bots.append(CallAwareBot(base, config['name'], config['version']))
            continue
        if config["name"] == "rule-based":
            bot = RuleBasedBot(config["name"], config["seed"])
        elif config["name"] == "mixed-imitation":
            settings = config["settings"]
            bot = MixedImitationBot(settings["tenhou_model_path"], settings["mjsoul_model_path"],
                                    settings["tenhou_weight"])
        elif config["name"] in ("mjsoul-imitation", "tenhou-imitation"):
            bot = ImitationBot(config["settings"]["model_path"])
            expected_policy = (MJSOUL_POLICY_VERSION if config["name"] == "mjsoul-imitation"
                               else TENHOU_POLICY_VERSION)
            if bot.policy != expected_policy or bot.policy != config["version"]:
                raise ValueError("Checkpoint policy does not match the configured bot policy")
        else:
            bot = LegalBot(config["name"], config["seed"])
        bots.append(bot)
    return bots
