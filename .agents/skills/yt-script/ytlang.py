#!/usr/bin/env python3
"""ytlang.py - shared text helpers so the YouTube tools work on English, Vietnamese and mixed text.

Every tool in this pack imports this file from its sibling folder (the same way chapters.py reuses
the transcript parser in yt-edit), so copying the whole `skills/` folder keeps them working.

Design rules, in one place so they stay consistent:
  * NFC first. Whisper, YouTube captions and a pasted title can each use a different Unicode form
    of the same Vietnamese letter. Normalise before measuring a length or matching a word.
  * Words are Unicode words (\\w), never [a-z]. The old [a-z0-9']+ tokeniser split "nhạy cảm" into
    "nh", "y", "c", "m".
  * Patterns for both languages run on every input. English and Vietnamese do not collide in
    practice, and mixed text ("5 tips cho người mới bắt đầu") is normal on a Vietnamese channel.
  * Only the choices that genuinely differ per language (how many words fit in a spoken hook,
    how to name a chapter) ask `is_vi()`.
  * Vietnamese is matched WITH its diacritics. Text typed without dấu is not detected as Vietnamese
    and will be scored as English. Captions and Whisper output always carry the marks.
"""
import re
import unicodedata

# A word is Vietnamese-marked if it carries a letter English does not use: ă â đ ê ô ơ ư, or any
# of the tone-marked vowels in Latin Extended Additional (U+1EA0-U+1EF9).
_VI_MARK = re.compile(r"[ăâđêôơưĂÂĐÊÔƠƯ\u1ea0-\u1ef9]")
_WORD = re.compile(r"[^\W_]+(?:['\u2019][^\W_]+)*", re.UNICODE)


def nfc(text):
    return unicodedata.normalize("NFC", text or "")


def words(text):
    """Unicode words, lower-cased, NFC. 'nhạy cảm' -> ['nhạy', 'cảm']."""
    return [w.lower() for w in _WORD.findall(nfc(text))]


def vi_ratio(text):
    ws = _WORD.findall(nfc(text))
    return (sum(1 for w in ws if _VI_MARK.search(w)) / len(ws)) if ws else 0.0


def is_vi(text, threshold=0.2):
    """True when at least a fifth of the words carry Vietnamese-only letters."""
    return vi_ratio(text) >= threshold


# Vietnamese words are one syllable per space-separated token, so a "word" count is a syllable
# count. A hook that fits ten seconds is about 9-24 English words and about 13-34 syllables.
SPOKEN_HOOK_WORDS = (9, 24)
SPOKEN_HOOK_SYLLABLES = (13, 34)


def hook_band(text):
    return SPOKEN_HOOK_SYLLABLES if is_vi(text) else SPOKEN_HOOK_WORDS


# Syllables that carry no topic. Used to compare a title with its thumbnail and to name chapters.
STOP_EN = set(
    "the a an of for to in on and or is are with your you my i this that it how what why".split()
)
STOP_VI = set(
    "và của là có không được cho với trong này đó những các một mình tôi bạn ta thì mà để như khi "
    "nào gì sao tại vì rất cũng đã sẽ đang lại ra vào lên xuống ở từ đến nếu hay hoặc nhưng còn "
    "cả nên phải thế vậy rồi đây kia ấy nó họ chúng em anh chị ông bà cái con chiếc thật "
    "ừ ờ ừm à ơi nhé nha nhỉ luôn".split()
)
STOP_ALL = STOP_EN | STOP_VI

# Filler cues in a transcript: a cue that is NOTHING but these is cut by yt-edit.
FILLER_ONLY_EN = (
    r"um+|uh+|er+|ah+|so|okay|ok|right|yeah|like|anyway|basically|actually|you know|i mean|"
    r"let me see|hold on"
)
FILLER_ONLY_VI = (
    r"ừm+|ừ+|ờ+|ờm+|ơ+|ư+|à+|ê|ừ thì|thì|kiểu|kiểu như|kiểu là|nói chung|nói chung là|đại loại|"
    r"đại loại là|ý là|ý mình là|là|rồi|rồi thì|thế|thế thì|vậy|vậy thì|để mình xem|để xem|"
    r"khoan đã|khoan|đợi chút|đợi tí|nhỉ|ok|okay"
)

# Vietnamese lexicon for hook scoring. Written with diacritics, matched case-insensitively.
YOU_VI = r"bạn|các bạn|anh chị|quý vị|của bạn|bản thân bạn"
STAKE_VI = (
    r"mất|lãng phí|bỏ cuộc|thất bại|hỏng|tốn|rủi ro|nguy hiểm|trước khi|dừng|đừng|không bao giờ|"
    r"chết|sai lầm|hối hận|thiệt|lỗ|cạn|sập|bỏ lỡ"
)
CURIOSITY_VI = (
    r"tại sao|vì sao|làm sao|làm thế nào|như thế nào|thế nào|sao lại|cho đến khi|trước khi|nhưng|"
    r"không ai|hầu như không|ngoại trừ|lý do|thật ra|thực ra|sự thật|bí mật|là gì|điều gì|cái gì|"
    r"chuyện gì"
)
CLOSED_VI = r"bởi vì|vì vậy|cho nên|do đó|có nghĩa là|nghĩa là"
VAGUE_VI = (
    r"tuyệt vời|đáng kinh ngạc|khủng khiếp|kinh khủng|siêu|cực kỳ|hoàn hảo|đỉnh cao|không thể tin|"
    r"bí quyết|thay đổi cuộc đời|cực đỉnh|vô cùng"
)
# "video" is left out on purpose: hookscore.FILLER already counts it, and counting it twice would
# change the English scores.
FILLER_VI = r"xin chào|chào các bạn|chào mừng|hôm nay|đăng ký|kênh|nói chung|kiểu như|thực sự|rất là"


def vi_re(alternatives):
    """Whole-word, case-insensitive matcher for a '|' list of Vietnamese words or phrases."""
    return re.compile(r"(?<!\w)(?:%s)(?!\w)" % alternatives, re.IGNORECASE)
