from dataclasses import dataclass


@dataclass(frozen=True)
class LocalePack:
    date_format: str
    currency_prefix: str = ""
    descriptions: tuple[str, ...] = ()


LOCALES = {
    "en": LocalePack("%Y-%m-%d"),
    # Fictional pinyin/ASCII strings work with the bundled core font.
    "zh_CN": LocalePack(
        "%Y/%m/%d",
        "¥",
        (
            "XUNI SHANGDIAN A",
            "XUNI XINSHUI",
            "XUNI ZHUANZHANG",
            "XUNI QU XIAN",
            "XUNI SHUIDIAN",
            "XUNI SHANGDIAN B",
            "XUNI LIXI",
            "XUNI FUWU FEI",
        ),
    ),
}


def get_locale(name: str) -> LocalePack:
    if name not in LOCALES:
        raise ValueError(f"locale must be one of: {', '.join(LOCALES)}")
    return LOCALES[name]
