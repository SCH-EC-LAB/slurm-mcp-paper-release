#!/usr/bin/env python3
"""참고문헌 번호를 본문에 처음 나오는 순서로 다시 매긴다.

    python3 build/renumber_refs.py          # 고친다
    python3 build/renumber_refs.py --check  # 순서가 맞는지만 본다(어긋나면 종료 코드 1)

- 본문은 paper/01, 02(「## References」 앞), 03, 04, 05 순서로 읽는다. 초록에는 인용이 없어야 한다.
- 인용은 정수만 든 대괄호다([3], [3, 5], [3-5]). 소수점이 든 구간([69.1, 89.8])은 건드리지 않는다.
- 목록에 없는 번호를 인용했거나 목록에 있는데 인용하지 않은 항목이 있으면 고치지 않고 죽는다.
"""
import re
import sys
from pathlib import Path

PAPER = Path(__file__).resolve().parent.parent / "paper"
FILES = ["01-introduction.md", "02-related-work.md", "03-method.md", "04-results.md", "05-discussion.md"]
CITE = re.compile(r"\[(\d+(?:\s*[,–-]\s*\d+)*)\](?!\()")


def expand(inner: str) -> list:
    nums = []
    for part in inner.split(","):
        part = part.strip()
        if re.search(r"[–-]", part):
            a, b = re.split(r"\s*[–-]\s*", part)
            nums += list(range(int(a), int(b) + 1))
        else:
            nums.append(int(part))
    return nums


def main() -> int:
    check = "--check" in sys.argv
    texts = {f: (PAPER / f).read_text(encoding="utf-8") for f in FILES}
    body2, sep, refs = texts["02-related-work.md"].partition("## References")
    if not sep:
        sys.exit("02-related-work.md 에 「## References」가 없다")
    bodies = dict(texts)
    bodies["02-related-work.md"] = body2
    if CITE.search((PAPER / "00-abstract.md").read_text(encoding="utf-8")):
        sys.exit("초록에 인용처럼 보이는 대괄호가 있다")
    order = []
    for f in FILES:
        for m in CITE.finditer(bodies[f]):
            for n in expand(m.group(1)):
                if n not in order:
                    order.append(n)
    items = dict((int(n), t) for n, t in re.findall(r"^\[(\d+)\] (.+)$", refs, flags=re.M))
    missing = [n for n in order if n not in items]
    unused = [n for n in items if n not in order]
    if missing or unused:
        sys.exit(f"인용했지만 목록에 없음: {missing} / 목록에 있지만 인용 안 함: {unused}")
    new = {old: i + 1 for i, old in enumerate(order)}
    if all(k == v for k, v in new.items()):
        print(f"참고문헌 {len(order)}편, 순서 맞음")
        return 0
    if check:
        print("순서가 어긋난다:", {k: v for k, v in new.items() if k != v})
        return 1

    def rep(m: re.Match) -> str:
        return "[" + ", ".join(str(x) for x in sorted(new[n] for n in expand(m.group(1)))) + "]"

    head = re.split(r"^\[\d+\] ", refs, maxsplit=1, flags=re.M)[0]
    new_refs = head + "\n\n".join(f"[{new[old]}] {items[old]}" for old in order) + "\n"
    for f in FILES:
        out = CITE.sub(rep, bodies[f])
        if f == "02-related-work.md":
            out = out + sep + new_refs
        (PAPER / f).write_text(out, encoding="utf-8")
    print(f"참고문헌 {len(order)}편을 다시 매겼다")
    return 0


if __name__ == "__main__":
    sys.exit(main())
