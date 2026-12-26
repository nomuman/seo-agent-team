"""Compare click-through rates with the previous impression mix held fixed."""
import argparse
import csv
from decimal import Decimal
from fractions import Fraction
import io
import re
import sys


HEADER = "segment,old_clicks,old_impressions,new_clicks,new_impressions"
DEMO = HEADER + "\nA,90,900,11,100\nB,1,100,18,900\n"
LIMIT = 65536


def segments(text):
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    if next(reader, None) != HEADER.split(","):
        raise ValueError
    seen = set()
    for row in reader:
        if len(row) != 5 or len(seen) >= 200:
            raise ValueError
        key = row[0].strip()
        if not key or key in seen or not all(re.fullmatch("[0-9]{1,16}", n) for n in row[1:]):
            raise ValueError
        seen.add(key)
        old, before, new, after = map(int, row[1:])
        if not before or not after or old > before or new > after:
            raise ValueError
        yield old, before, new, after
    if len(seen) < 2:
        raise ValueError


def percent(value, signed=False):
    scaled = Decimal(value.numerator * 100) / Decimal(value.denominator)
    sign = "+" if signed else ""
    label = f"{scaled:{sign}.4f}"
    if value and Decimal(label) == 0:
        return f"{scaled:{sign}.4e}"
    return label


def reference_check(previous, current):
    """Interpolate audience shares, keeping each segment's rate change fixed."""
    print(f"Within segments at current shares: {percent(current, signed=True)} pp")
    if previous * current < 0:
        crossing = previous / (previous - current)
        print(f"Direction is reference-sensitive. Approximate break-even at "
              f"{percent(crossing)}% of the way from previous to current shares.")
        print("Report both estimates before choosing an audience to optimize for.")
    elif previous == current == 0:
        print("Within-segment estimate is flat at both reference mixes.")
    elif previous == 0 or current == 0:
        print("Within-segment estimate is flat at one endpoint. Report both estimates.")
    else:
        print("Same test with either mix: same direction throughout this blend.")


def report(rows):
    old, before, new, after = map(sum, zip(*rows))
    start = Fraction(old, before)
    end = Fraction(new, after)
    fixed = sum(Fraction(b * c, d) for _, b, c, d in rows) / before
    changes = [Fraction(c, d) - Fraction(a, b) for a, b, c, d in rows]
    print(f"Observed CTR: {percent(start)}% -> {percent(end)}%")
    print(f"Current CTR with previous impression shares: {percent(fixed)}%")
    print(f"Within segments {percent(fixed-start, signed=True)} pp | Mix {percent(end-fixed, signed=True)} pp")
    if (end < start and min(changes) > 0) or (end > start and max(changes) < 0):
        print("Reversal. Every segment moved against the overall CTR.")
    elif (end - start) * (fixed - start) < 0:
        print("Opposing directions. The fixed-mix change runs against the overall CTR.")
    current = sum(delta * row[3] for row, delta in zip(rows, changes)) / after
    reference_check(fixed - start, current)
    print("Check the segment definitions and counts before attributing this change to the article.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", help="use two fictional segments")
    demo = parser.parse_args().demo
    if demo:
        print("Fictional data")
        print(DEMO)
        rows = list(segments(DEMO))
    else:
        try:
            raw = sys.stdin.buffer.read(LIMIT + 1)
            if len(raw) > LIMIT:
                raise ValueError
            rows = list(segments(raw.decode("utf-8-sig")))
        except (ValueError, csv.Error, OSError):
            parser.exit(2, f"Check UTF-8 CSV (up to 64 KiB). Expected header: {HEADER}\n"
                           "Supply 2-200 unique segments. Use whole counts (1-16 digits) with "
                           "positive impressions and no more clicks than impressions in both periods.\n")
    report(rows)


if __name__ == "__main__":
    main()
