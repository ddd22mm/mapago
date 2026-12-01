"""Only expose rule switches implemented by the pinned engine."""

from mapago_tools.engine_probe import RULE_PRESETS

RULE_OPTIONS = {
    'allows_ron_on_ankan_for_kokushi_musou': ('국사무쌍 암깡 창깡', '국사무쌍 대기에서 암깡에 론 허용'),
    'is_kokushi_musou_13machi_double': ('국사무쌍 13면 대기', '더블 역만 적용'),
    'is_suuankou_tanki_double': ('스안커 단기', '더블 역만 적용'),
    'is_junsei_chuurenpoutou_double': ('순정 구련보등', '더블 역만 적용'),
    'is_daisuushii_double': ('대사희', '더블 역만 적용'),
    'yakuman_pao_is_liability_only': ('책임 지불 범위 제한', 'ON: 책임 역만 부분만 / OFF: 복합 역만 전체를 책임 지불 계산에 포함'),
    'sanchaho_is_draw': ('삼가화 유국', '세 명의 동시 론을 유국 처리'),
    'kuikae_forbidden': ('쿠이카에 금지', '울기 직후 같은 패·스지 바꿔치기 금지'),
    'dealer_first_discard_is_tedashi': ('친 첫 타패 기록', '최초 배패의 첫 타패를 테다시로 기록'),
}


def validate_options(options):
    if not isinstance(options, dict) or set(options) - RULE_OPTIONS.keys():
        raise ValueError('지원하지 않는 규칙 설정입니다.')
    if any(type(value) is not bool for value in options.values()):
        raise ValueError('규칙 설정은 ON/OFF 값이어야 합니다.')


def build_rule(preset, options=None):
    if type(preset) is not str or preset not in RULE_PRESETS:
        raise ValueError('지원하지 않는 규칙 프리셋입니다.')
    options = {} if options is None else options
    validate_options(options)
    rule = RULE_PRESETS[preset]()
    for key, value in options.items():
        setattr(rule, key, value)
    return rule


def rule_catalog():
    return {
        'presets': {name: {key: getattr(factory(), key) for key in RULE_OPTIONS}
                    for name, factory in RULE_PRESETS.items()},
        'options': [{'key': key, 'label': label, 'description': description}
                    for key, (label, description) in RULE_OPTIONS.items()],
    }
