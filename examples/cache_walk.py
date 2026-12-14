# SPDX-License-Identifier: Apache-2.0
"""Teaching model for the four selected CPU sink cases. No model I/O."""
import argparse


def walk(capacity):
    # The list is ordered from oldest to newest. One layer, no in-flight I/O.
    slots = []
    for name, ids in [("A", [1, 2]), ("B", [3, 1]), ("C", [3, 3, 4, 1]),
                      ("D", [1, 3]), ("probe", [4])]:
        protected = set(slots).intersection(ids)
        hits = sum(expert in protected for expert in ids)
        for expert in ids:
            if expert in protected:
                slots.remove(expert)
                slots.append(expert)
        admitted = 0
        for expert in ids:
            if expert in slots:
                continue
            if len(slots) == capacity:
                victim = next((x for x in slots if x not in protected), None)
                if victim is None:
                    continue  # read into a temporary buffer for this round
                slots.remove(victim)
            slots.append(expert)
            protected.add(expert)
            admitted += 1
        misses = len(ids) - hits
        yield name, ids, (hits, misses, admitted, 3 * misses), sorted(slots)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--slots", type=int, choices=(2, 3), default=2)
    n = parser.parse_args().slots
    expected = [(0, 2, 2, 6), (1, 1, 1, 3), (3, 1, n - 2, 3), (2, 0, 0, 0),
                (0, 1, 1, 3) if n == 2 else (1, 0, 0, 0)]
    print("round  requests       hits misses admitted reads  resident")
    for i, (name, ids, counts, slots) in enumerate(walk(n)):
        print(f"{name:6} {str(ids):14} {counts[0]:4} {counts[1]:6} "
              f"{counts[2]:8} {counts[3]:5}  {slots}")
        if counts != expected[i]:
            raise RuntimeError(f"{name}: expected {expected[i]}, got {counts}")
    print(f"PASS: {n} slots, 4 rounds + probe")


if __name__ == "__main__":
    main()
