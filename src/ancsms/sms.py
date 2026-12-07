"""SMS sizes. A message in the GSM-7 alphabet fits 160 characters, or 153 per part when split;
any other character (an emoji, a curly quote) switches the whole message to UCS-2: 70, or 67 per
part. Every part costs the sender, so replies stay in GSM-7 and within two parts."""

GSM7_BASIC = set(
    "@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞÆæßÉ !\"#¤%&'()*+,-./0123456789:;<=>?"
    "¡ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§¿abcdefghijklmnopqrstuvwxyzäöñüà"
)
GSM7_EXTENDED = set("^{}\\[~]|€")  # each costs two characters (an escape plus the character)

PLAIN = {"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-",
         "…": "...", " ": " "}


def to_gsm7(text: str) -> str:
    """Replaces typographic characters a model likes to write with plain GSM-7 ones."""
    return "".join(PLAIN.get(ch, ch) for ch in text)


def is_gsm7(text: str) -> bool:
    return all(ch in GSM7_BASIC or ch in GSM7_EXTENDED for ch in text)


def parts(text: str) -> int:
    """Number of SMS parts the text takes."""
    if is_gsm7(text):
        length = sum(2 if ch in GSM7_EXTENDED else 1 for ch in text)
        single, multi = 160, 153
    else:
        length = len(text.encode("utf-16-le")) // 2
        single, multi = 70, 67
    if length <= single:
        return 1
    return -(-length // multi)
