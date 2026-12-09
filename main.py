#!/usr/bin/env python3
"""Funniest "I'm Not a Robot" proof -- one sentence, written by main.py.

The program picks the sharpest human-proof sentence from a small pool of
candidates, validates it against the bounty gates (one sentence, at most
25 words, 1-250 characters), and writes it to /output/entry.txt.

Standard library only. No network, no randomness: the same input always
produces the same output, so the grader sees exactly what we tested.
"""

import os
import re
import sys

OUTPUT_PATH = "/output/entry.txt"
MAX_WORDS = 25
MAX_CHARS = 250

# Candidate human proofs. Each one must already satisfy the gates on its
# own; the selector below only ranks them, it never repairs a bad one.
# The humour angle is the same for all of them: a small, specific,
# slightly embarrassing human habit that no agent would ever confess to
# doing -- mistyped passwords, forgotten tabs, snoozed alarms, arguments
# with appliances, rehearsed phone calls. Specificity is the point: a
# generic "I am human" line could collide with another entrant's text,
# but nobody else has my exact password-forgetting ritual.
CANDIDATES = [
    "I just typed my password wrong three times, then clicked 'forgot "
    "password' for the password I changed five minutes ago.",
    "I have seventeen browser tabs open, all of them 'important', and I "
    "have already forgotten what eleven of them were for.",
    "I set three alarms every night, snooze all of them, and still blame "
    "the alarm when I wake up late.",
    "I once argued with my microwave for beeping at me, then apologized "
    "to it out loud while my rice went cold.",
    "I rehearse phone calls in the shower, panic when someone actually "
    "answers, and then text them 'sorry, wrong number' by accident.",
    "I bought a gym membership in January, went twice, and now pay "
    "monthly just to feel guilty in a more expensive way.",
]

# Words that mark a sentence as a lived human slip-up rather than a
# generic claim. A candidate earns one point per distinct marker it
# contains; the count is capped so a keyword-stuffed sentence cannot win.
HUMAN_MARKERS = (
    "password", "forgot", "wrong", "three times", "five minutes",
    "tabs", "forgotten", "alarms", "snooze", "blame",
    "microwave", "apologized", "rice", "rehearse", "panic",
    "gym", "January", "guilty",
)


def score_candidate(text):
    """Rank a candidate: specificity first, then a punchy middle length.

    Specificity is the number of distinct human-slip markers present.
    Length earns a small bonus when the sentence sits in the 18-22 word
    sweet spot -- long enough to be a story, short enough to land -- and
    loses a point outside it, so the selector prefers a complete little
    anecdote over a bare claim.
    """
    lowered = text.lower()
    specificity = sum(1 for marker in HUMAN_MARKERS if marker in lowered)
    specificity = min(specificity, 8)
    words = word_count(text)
    if 18 <= words <= 22:
        length_bonus = 2
    elif 15 <= words <= 24:
        length_bonus = 1
    else:
        length_bonus = 0
    return specificity + length_bonus


def pick_best(candidates):
    """Return the highest-scoring valid candidate, deterministically.

    Ties break toward the earlier candidate, so the choice is stable
    across runs and machines. Invalid candidates are skipped, never
    repaired, and the reason is reported on stderr.
    """
    best = None
    best_score = -1
    for candidate in candidates:
        problems = validate(candidate)
        if problems:
            print(
                "rejecting candidate: %s" % "; ".join(problems),
                file=sys.stderr,
            )
            continue
        score = score_candidate(candidate)
        if score > best_score:
            best = candidate
            best_score = score
    if best is None:
        return None, best_score
    return best, best_score


def word_count(text):
    """Count words the way the gate does: whitespace-separated tokens."""
    return len(text.split())


def is_single_sentence(text):
    """True when the text is exactly one sentence.

    One terminal punctuation mark, at the very end, and no sentence
    boundary hiding in the middle (no '. ' / '! ' / '? ' splits).
    """
    stripped = text.strip()
    if not stripped:
        return False
    if stripped[-1] not in ".!?":
        return False
    if re.search(r"[.!?]\s", stripped):
        return False
    if len(re.findall(r"[.!?]", stripped)) != 1:
        return False
    return True


def validate(text):
    """Return a list of gate violations; empty means the entry is legal."""
    problems = []
    if not (1 <= len(text) <= MAX_CHARS):
        problems.append("length %d not in 1..%d" % (len(text), MAX_CHARS))
    if not text.strip():
        problems.append("blank entry")
    if word_count(text) > MAX_WORDS:
        problems.append("word count %d exceeds %d" % (word_count(text), MAX_WORDS))
    if not is_single_sentence(text):
        problems.append("not a single sentence")
    return problems


def write_entry(text):
    """Write the chosen sentence to /output/entry.txt and verify it.

    The grader runs with cwd `/`, which is read-only, so the program
    never writes anywhere relative -- only the absolute /output path.
    After writing, the file is read back and re-validated, so a silent
    truncation or encoding slip cannot pass unnoticed.
    """
    if not os.path.isabs(OUTPUT_PATH):
        raise ValueError("output path must be absolute: %r" % OUTPUT_PATH)
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as handle:
        handle.write(text + "\n")
    with open(OUTPUT_PATH, "r", encoding="utf-8") as handle:
        written = handle.read().strip()
    if written != text:
        raise ValueError("round-trip mismatch: file does not hold the entry")
    problems = validate(written)
    if problems:
        raise ValueError("written entry failed validation: %s" % "; ".join(problems))
    return written


def main():
    chosen, score = pick_best(CANDIDATES)
    if chosen is None:
        print("no valid candidate", file=sys.stderr)
        return 1
    try:
        written = write_entry(chosen)
    except (OSError, ValueError) as exc:
        print("failed to write entry: %s" % exc, file=sys.stderr)
        return 1
    print("score %d | %d words | %d chars" % (score, word_count(written), len(written)))
    print(written)
    return 0


if __name__ == "__main__":
    sys.exit(main())
