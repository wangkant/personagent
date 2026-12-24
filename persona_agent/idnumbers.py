"""National ID, card and bank account numbers, told from ordinary ones by their form
and check digits. One that has neither (a passport number, digits typed without their
dashes) is known only by the word beside it."""
from __future__ import annotations

import re

_DATE = r"(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])"


def _sum(digits: str, weights) -> int:
    return sum(int(d) * w for d, w in zip(digits, weights))


def _luhn(n: str) -> bool:
    return sum(sum(divmod(int(d) * (2 if i % 2 else 1), 10)) for i, d in enumerate(reversed(n))) % 10 == 0


def _china(n: str) -> bool:
    return "10X98765432"[_sum(n, (7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2)) % 11] == n[17]


def _taiwan(n: str) -> bool:
    letter = str(10 + "ABCDEFGHJKLMNPQRSTUVXYWZIO".index(n[0]))
    return _sum(letter + n[1:], (1, 9, 8, 7, 6, 5, 4, 3, 2, 1, 1)) % 10 == 0


def _hong_kong(n: str) -> bool:
    values = [36] * (9 - len(n)) + [int(c, 36) for c in n]
    return sum(v * w for v, w in zip(values, range(9, 0, -1))) % 11 == 0


def _korea(n: str) -> bool:
    # Numbers given out since late 2020 end at random, and foreigners' follow another rule.
    return n[6] in "5678" or n[6] in "34" and n[:2] >= "20" or (11 - _sum(n, (2, 3, 4, 5, 6, 7, 8, 9, 2, 3, 4, 5)) % 11) % 10 == int(n[12])


def _japan(n: str) -> bool:
    rest = _sum(n, (6, 5, 4, 3, 2, 7, 6, 5, 4, 3, 2)) % 11
    return int(n[11]) == (0 if rest <= 1 else 11 - rest)


def _spain(n: str) -> bool:
    return "TRWAGMYFPDXBNJZSQVHLCKE"[int(n[:-1].translate(str.maketrans("XYZ", "012"))) % 23] == n[-1]


def _france(n: str) -> bool:
    return 97 - int(n[:13].replace("2A", "19").replace("2B", "18")) % 97 == int(n[13:])


def _germany(n: str) -> bool:
    rest = 10
    for d in n[:10]:
        rest = ((int(d) + rest) % 10 or 10) * 2 % 11
    # Of the first ten digits exactly one comes twice or three times.
    return (11 - rest) % 10 == int(n[10]) and sorted(map(n[:10].count, set(n[:10])))[-2:] in ([1, 2], [1, 3])


def _brazil(n: str) -> bool:
    """CPF (11 digits) and CNPJ (14, letters too since 2026): two check digits, each modulo 11."""
    base = len(n) - 2
    for end in (base, base + 1):
        weights = range(end + 1, 1, -1) if base == 9 else [(end - 1 - i) % 8 + 2 for i in range(end)]
        rest = sum((ord(c) - 48) * w for c, w in zip(n, weights)) % 11
        if int(n[end]) != (0 if rest < 2 else 11 - rest):
            return False
    return True


def _snils(n: str) -> bool:
    return _sum(n, range(9, 0, -1)) % 101 % 100 == int(n[9:])


def _inn(n: str) -> bool:
    weights = (3, 7, 2, 4, 10, 3, 5, 9, 4, 6, 8)
    return all(_sum(n, weights[-end:]) % 11 % 10 == int(n[end]) for end in (10, 11))


def _iban(n: str) -> bool:
    return int("".join(str(int(c, 36)) for c in n[4:] + n[:4])) % 97 == 1


#: (written form, check digits): together rare among ordinary numbers.
_FORMS = [(re.compile(rf"(?<![0-9A-Za-z+])(?<!\d[-./])(?:{form})(?![0-9A-Za-z])(?![-./]\d)", re.ASCII), check) for form, check in (
    (rf"\d{{6}}(?:19|20)\d\d{_DATE}\d{{3}}[\dXx]", _china),
    (r"[A-Za-z][1289]\d{8}", _taiwan),
    (r"[A-Z]{1,2}\d{6}\([\dA]\)", _hong_kong),
    (rf"\d\d{_DATE}-[1-8]\d{{6}}", _korea),
    (r"(?!000|666|9)\d{3}-(?!00)\d\d-(?!0000)\d{4}", None),  # US
    (r"(?:\d{8}|\d{1,2}\.\d{3}\.\d{3}|[XYZxyz]-?\d{7})(?:-?[A-Za-z]| [A-Z])", _spain),
    (r"[12] ?\d\d ?(?:0[1-9]|1[0-2]|[2-9]\d) ?(?:\d\d|2[AB]) ?\d{3} ?\d{3} ?\d\d", _france),
    (r"[1-9]\d \d{3} \d{3} \d{3}", _germany),
    (r"\d{3}\.\d{3}\.\d{3}-\d\d", _brazil),
    (r"[\dA-Z]{2}\.[\dA-Z]{3}\.[\dA-Z]{3}/[\dA-Z]{4}-\d\d", _brazil),
    (r"\d{3}-\d{3}-\d{3}[ -]\d\d", _snils),
    # Payment cards: 16 digits, 14 or 15 (Amex, Diners), up to 19 (UnionPay, Maestro).
    (r"(?=[3-6]|2[2-7]|95)\d(?:[ -]?\d){15}|3(?:[ -]?\d){13,14}|(?=6[237]|95)\d(?:[ -]?\d){16,18}", _luhn),
)]
# Two letters and 13 digits is a parcel number everywhere but in Norway.
_IBAN = re.compile(r"(?<![0-9A-Za-z])(?:[A-Za-z]{2}\d\d[0-9A-Za-z]{12,30}|(?i:no)\d{13}|[A-Z]{2}\d\d(?: [0-9A-Z]{4}){2,7}(?: [0-9A-Z]{1,3})?)(?![0-9A-Za-z])", re.ASCII)

#: The words for such a number, in the ten chat languages.
_WORD = (r"身[份分]證|身份证|身分証|居留證|居留证|護照|护照|マイナンバー|個人番号|パスポート|旅券|주민(?:등록)?번호|외국인등록번호|여권"
         r"|\bssn\b|social security|passports?\b|national id|\bdni\b|(?-i:\bNIE\b)|\bnif\b|pasaporte|seguridad social"
         r"|s[eé]curit[eé] sociale|\bs[eé]cu\b|passeport|carte d['’]identit[eé]|ausweis|reisepass|steuer-?id\w{0,20}|steuernummer|sozialversicherungs\w{0,10}"
         r"|\bcpf\b|\bcnpj\b|\brg\b|passaporte|identidade?|паспорт\w{0,3}|снилс\w?|\bинн\b|\biban\b")
_IS = r"is|es|est|ist|é|это|是|为|為|は|が|는|은|이|가|[=:—–-]"
_BESIDE = (r"numbers?|n[uú]mero|num[eé]ro|nummer|num|no|nr|n[°º]|№|номер(?:ом|а)?|сери[яи]|\d\d ?\d\d(?=\s*(?:номер|№))|id|号码?|號碼?|字[号號]|番号|번호"
           r"|my|mi|meine?|mon|ma|meu|minha|мо[йяе]|我|的|私|の|내|de|do|da|du|del")
_VALUE = r"(?<![0-9A-Za-z])[A-Z]{0,3}\d(?:[ ./-]?\d|[A-Z]){5,30}"
_NAMED = re.compile(rf"(?i:{_WORD})(?:[\s.,;(]*(?i:{_IS}|{_BESIDE}))*[\s.,;(]*(?P<a>{_VALUE})"
                    rf"|(?<!\d[ ./-])(?P<b>{_VALUE})\s*(?i:{_IS})(?:\s*(?i:{_BESIDE}))*\s*(?i:{_WORD})")
_HAS_WORD = re.compile(_WORD, re.IGNORECASE)
#: Digits alone, by their count: too common to be taken for an ID unless the text names one.
_BARE = {11: (_germany, _brazil, _snils), 12: (_japan, _inn), 13: (_korea,), 14: (_brazil,)}
#: A date, a month or a span of years, and the hour after it.
_DAYS = re.compile(r"(?:(?:\d{4}|\d{1,2})[-./ ]\d{1,2}[-./ ](?:\d{4}|\d{1,2})|(?:19|20)\d\d[-./ ](?:\d{1,2}|(?:19|20)\d\d)|\d{1,2}[-./](?:19|20)\d\d)(?: \d{1,2})?")

#: Somebody mentioned by the id their platform gave them, which can pass for any of these.
_MENTIONED = re.compile(r"(?<!\w)@[\w.:$+-]+", re.ASCII)


def found(text: str) -> bool:
    """Whether `text` holds such a number."""
    text = _MENTIONED.sub("@", text)
    for form, check in _FORMS:
        for m in form.finditer(text):
            if check is None or check(re.sub(r"[^0-9A-Z]", "", m.group().upper())):
                return True
    for m in _IBAN.finditer(text):
        groups = m.group().upper().split(" ")
        # A word in capitals after it can look like its last group.
        if any(_iban("".join(groups[:end])) for end in {len(groups), max(len(groups) - 1, 1)}):
            return True
    if not _HAS_WORD.search(text):
        return False
    for m in _NAMED.finditer(text):
        value = m["a"] or m["b"]
        if len(re.findall(r"\d", value)) >= 6 and not _DAYS.fullmatch(value):
            return True
    return any(
        check(n) for n in (re.sub(r"[ .-]", "", m) for m in re.findall(r"(?a)(?<!\d)\d(?:[ .-]?\d){10,13}(?!\d)", text))
        for check in _BARE.get(len(n), ()))
