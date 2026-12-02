"""OCR-like errors for resumes that imitate a scan."""

from .skill_vocabulary import SKILLS

PROTECTED_WORDS = {w.lower() for names in SKILLS.values() for n in names for w in n.split()}


def _ocr_noise(rng, line):
    """Mimic OCR errors on ordinary prose; contact details and skills stay readable."""
    words = line.split(" ")
    for i, word in enumerate(words):
        if (word.isalpha() and word.islower() and len(word) > 4
                and word not in PROTECTED_WORDS and rng.random() < 0.12):
            old, new = rng.choice((("m", "rn"), ("l", "1"), ("o", "0"), ("e", "c")))
            words[i] = word.replace(old, new, 1)
    return " ".join(words)
