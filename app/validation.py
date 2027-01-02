"""Input rules shared by the Add child form and, later, the roster upload."""
import unicodedata

MAX_KID_NAME_LENGTH = 60
KID_NAME_ERROR = "Name can contain only letters, spaces, hyphens and apostrophes."


def validate_kid_name(raw):
    """Return the cleaned name, or raise ValueError with a message for the user."""
    if not isinstance(raw, str):
        raise ValueError(KID_NAME_ERROR)
    # NFC: "é" typed as one character or as "e" + accent becomes the same name.
    name = " ".join(unicodedata.normalize("NFC", raw).split()).replace("’", "'")

    # Unicode categories: L* is a letter, M* an accent or vowel sign that belongs
    # to a letter (Hindi and other alphabets need these).
    kinds = [unicodedata.category(char)[0] for char in name]
    allowed = all(kind in "LM" or char in " -'" for char, kind in zip(name, kinds))
    if not allowed or "L" not in kinds or len(name) > MAX_KID_NAME_LENGTH:
        raise ValueError(KID_NAME_ERROR)
    return name
