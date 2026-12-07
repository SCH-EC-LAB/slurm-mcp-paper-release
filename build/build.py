#!/usr/bin/env python3
"""paper/ 의 절별 원고를 IEEEtran conference 2단으로 조판해 쪽수를 잰다.

    python3 build/build.py [이름] [--abstract-words N]

- 원고는 paper/0*.md 를 그대로 읽는다(고치지 않는다). 출력은 build/out/<이름>.tex·.pdf.
- 표·그림 번호는 원고 md 의 번호가 곧 조판 번호다(v11 부터 첫 인용 순서로 매겼다). 조판 뒤 .aux 의 번호와
  md 번호가 다르거나, 본문 첫 인용이 번호 순서가 아니거나, 미해결 참조가 있으면 알리고 종료 코드 1 로 끝난다.
- 표 IV·V(제출 메모리 시험, 통제 비교 본표)는 원고 md 표 대신 build/tables.tex(make_tables.py 출력)를 넣는다.
  두 쪽이 같은지는 make_tables.py --check 로 본다.
- 표 I·II·III·VI·VII 은 원고 md 표를 그대로 옮기고, 그림은 2단 폭으로 넣는다. 원고에서 {width=50%} 인 그림은 1단 폭으로,
  같은 이름의 .pdf 가 있으면 .png 대신 그것을 넣는다. 그림은 처음 언급한 문단 뒤로 옮기되, 한 문단이 여러 그림을
  처음 언급하면 언급한 순서대로 놓는다.
- 표·그림 캡션 안의 「Table N」「Fig. n」도 본문과 같이 \ref 로 바꾼다.
- 참고문헌은 02-related-work.md 끝 목록을 번호 그대로 thebibliography 로 옮긴다.
- 초록은 paper/00-abstract.md 를 쓰고, 없으면 --abstract-words 만큼 채움 글을 넣는다(기본 200, 쪽수 측정용).
  --pad-words N 은 본문 끝에 N단어를 더해 10쪽까지 남은 여유를 잰다.
pandoc·tectonic·pdfinfo 가 필요하다.
"""
import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAPER = ROOT / "paper"
BUILD = ROOT / "build"
OUT = BUILD / "out"
TITLE = "Auditing a Slurm MCP Tool That LLM Agents Call: A Single-Cluster, Single-Model Case Study"
GENERATED = {"IV": "tab:ifl", "V": "tab:main"}
# 긴 글이 든 표는 열 폭을 정해 준다(번호 → (열 지정, 환경)). 없으면 가운데 정렬 열로 둔다.
TABLE_SPECS = {"I": (r"p{0.27\columnwidth} p{0.63\columnwidth}", "table"),
               "II": (r"l c p{0.25\textwidth} p{0.42\textwidth}", "table*")}


def pandoc(md: str, *extra: str) -> str:
    return subprocess.run(["pandoc", "-f", "markdown+raw_tex", "-t", "latex", "--wrap=preserve", *extra],
                          input=md, capture_output=True, text=True, check=True).stdout


def cites(text: str) -> str:
    def rep(m: re.Match) -> str:
        nums = []
        for part in m.group(1).split(","):
            part = part.strip()
            if re.search(r"[–-]", part):
                a, b = re.split(r"\s*[–-]\s*", part)
                nums += [str(x) for x in range(int(a), int(b) + 1)]
            else:
                nums.append(part)
        return "\\cite{" + ",".join(f"r{n}" for n in nums) + "}"
    return re.sub(r"\[(\d+(?:\s*[,–-]\s*\d+)*)\](?!\()", rep, text)


def cell(s: str) -> str:
    return pandoc(cites(s)).strip() if s else ""


def table(caption: str, num: str, rows: list) -> list:
    ncol = len(rows[0])
    if num in TABLE_SPECS:
        spec, env = TABLE_SPECS[num]
    else:
        spec, env = "l" + "c" * (ncol - 1), ("table" if ncol <= 4 else "table*")
    tex = ["```{=latex}", f"\\begin{{{env}}}[t]", "\\centering", "\\footnotesize",
           f"\\caption{{{cell(caption)}}}", f"\\label{{tab:{num}}}", f"\\begin{{tabular}}{{{spec}}}", "\\toprule"]
    for j, r in enumerate(rows):
        tex.append(" & ".join(cell(c) for c in r) + r" \\")
        if j == 0:
            tex.append("\\midrule")
    return tex + ["\\bottomrule", "\\end{tabular}", f"\\end{{{env}}}", "```"]


def floats(text: str) -> str:
    """md 표(앞 줄의 *Table N. 캡션*)와 그림을 LaTeX float 로 바꾼다."""
    lines, res, i = text.split("\n"), [], 0
    while i < len(lines):
        ln = lines[i]
        m = re.match(r"^\*Table ([IVX]+)\. (.*)\*$", ln.strip())
        if m:
            num, caption = m.groups()
            i += 1
            groups, cur = [], []
            while i < len(lines) and not lines[i].startswith(("#", "*Table ")):
                l2 = lines[i]
                if l2.startswith("|"):
                    if not re.match(r"^\|[-| :]+\|$", l2):
                        cur.append([c.strip() for c in l2.strip().strip("|").split("|")])
                elif cur:
                    groups.append(cur); cur = []
                    if num not in GENERATED or len(groups) == 1:
                        break
                elif num in GENERATED and l2.strip() and not groups:
                    pass  # 생성 표의 '(a) ...' 같은 소제목
                elif l2.strip() and groups:
                    pass
                i += 1
            if cur:
                groups.append(cur)
            if num in GENERATED:
                res += ["```{=latex}", f"\\GENTABLE{{{GENERATED[num]}}}", "```"]
            else:
                res += table(caption, num, groups[0])
            continue
        m = re.match(r"^!\[Fig\. (\d+)\. (.*)\]\((.*?)\)(\{.*\})?\s*$", ln)
        if m:
            n, cap, path, attr = m.group(1), m.group(2), m.group(3), m.group(4) or ""
            img = PAPER / path
            if img.with_suffix(".pdf").exists():
                img = img.with_suffix(".pdf")
            env, width = ("figure", "\\columnwidth") if "width=50%" in attr else ("figure*", "\\textwidth")
            res += ["```{=latex}", f"\\begin{{{env}}}[t]", "\\centering",
                    f"\\includegraphics[width={width}]{{{img}}}",
                    f"\\caption{{{cell(cap)}}}", f"\\label{{fig:{n}}}", f"\\end{{{env}}}", "```"]
            i += 1
            continue
        res.append(ln); i += 1
    return "\n".join(res)


def hoist_figures(md: str) -> str:
    """그림 줄을 그 그림을 처음 언급한 문단 바로 뒤로 옮긴다(2단 float 는 다음 쪽 위에만 놓이므로)."""
    paras = md.split("\n\n")
    figs = [(re.match(r"^!\[Fig\. (\d+)\.", p.strip()).group(1), p) for p in paras
            if re.match(r"^!\[Fig\. \d+\.", p.strip())]
    paras = [p for p in paras if not re.match(r"^!\[Fig\. \d+\.", p.strip())]
    after: dict = {}
    for n, fig in figs:
        pat = re.compile(rf"\bFig\. {n}\b")
        at = next((i for i, p in enumerate(paras) if pat.search(p)), len(paras) - 1)
        m = pat.search(paras[at])
        after.setdefault(at, []).append((m.start() if m else len(paras[at]), int(n), fig))
    out = []
    for i, p in enumerate(paras):
        out.append(p)
        # 한 문단이 여러 그림을 처음 언급하면 문단 안에서 언급한 순서대로 놓는다.
        out += [fig for _, _, fig in sorted(after.get(i, []))]
    return "\n\n".join(out)


def citation_order(md: str) -> list:
    """본문(캡션 줄 제외)에서 표·그림이 처음 인용되는 순서가 번호 순서인지 본다. 어긋난 것을 돌려준다."""
    body = "\n".join(ln for ln in md.split("\n") if not ln.startswith(("*Table ", "![")))
    roman = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10}
    bad = []
    for kind, pat, val in (("Table", r"\bTables? ([IVX]+)\b", lambda x: roman[x]), ("Fig.", r"\bFig\. (\d+)\b", int)):
        first: dict = {}
        for m in re.finditer(pat, body):
            first.setdefault(val(m.group(1)), m.start())
        order = [n for n, _ in sorted(first.items(), key=lambda kv: kv[1])]
        if order != sorted(order):
            bad.append(f"{kind} 첫 인용 순서가 번호 순서가 아니다: {order}")
        declared = {val(x) for x in re.findall(r"^\*Table ([IVX]+)\. " if kind == "Table" else r"^!\[Fig\. (\d+)\. ", md, flags=re.M)}
        if declared - set(first):
            bad.append(f"{kind} {sorted(declared - set(first))} 은 본문에서 인용되지 않는다")
        if set(first) - declared:
            bad.append(f"{kind} {sorted(set(first) - declared)} 을 인용했는데 그런 표·그림이 없다")
    return bad


def numbering(aux: str) -> list:
    """조판이 매긴 번호(.aux)가 원고 md 의 번호와 같은지 본다. 다른 것을 돌려준다."""
    want = {lab: num for num, lab in GENERATED.items()}
    bad = []
    for kind, key, got in re.findall(r"\\newlabel\{(tab|fig):([^}]+)\}\{\{([^}]*)\}", aux):
        label = f"{kind}:{key}"
        expect = want.get(label, key)
        if got != expect:
            bad.append(f"{label}: 원고 번호 {expect}, 조판 번호 {got}")
    return bad


def section(md: str) -> str:
    md = re.sub(r"^## [IVX]+\. ", "## ", md, flags=re.M)
    md = re.sub(r"^### [A-Z]\. ", "### ", md, flags=re.M)
    def refs(ln: str) -> str:
        # 캡션 줄은 맨 앞의 「*Table N. 」「![Fig. n. 」만 남기고(floats 가 읽는다) 그 뒤의 참조는 본문처럼 바꾼다.
        head = re.match(r"^(\*Table [IVX]+\. |!\[Fig\. \d+\. )", ln)
        pre, ln = (head.group(1), ln[head.end():]) if head else ("", ln)
        ln = re.sub(r"\bTables? ([IVX]+)\b", lambda m: f"Table \\ref{{{GENERATED.get(m.group(1), 'tab:' + m.group(1))}}}", ln)
        return pre + re.sub(r"\bFig\. (\d+)\b", r"Fig. \\ref{fig:\1}", ln)
    md = "\n".join(refs(ln) for ln in md.split("\n"))
    return pandoc(floats(cites(md)), "--shift-heading-level-by=-1")


def bibliography(refs: str) -> str:
    items = re.findall(r"^\[(\d+)\] (.+)$", refs, flags=re.M)
    out = ["\\begin{thebibliography}{99}"]
    out += [f"\\bibitem{{r{n}}} {cell(t)}" for n, t in items]
    return "\n".join(out + ["\\end{thebibliography}"])


def gentables() -> dict:
    src = (BUILD / "tables.tex").read_text()
    found = {}
    for m in re.finditer(r"\\begin\{(table\*?)\}.*?\\end\{\1\}", src, flags=re.S):
        lab = re.search(r"\\label\{(.*?)\}", m.group(0)).group(1)
        found[lab] = m.group(0)
    return found


def filler(words: int) -> str:
    base = ("lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod tempor "
            "incididunt ut labore et dolore magna aliqua ut enim ad minim veniam quis").split()
    return "% FILLER\n" + " ".join(base[i % len(base)] for i in range(words))


PREAMBLE = r"""\documentclass[conference]{IEEEtran}
\usepackage[T1]{fontenc}
\usepackage{newtxtext,newtxmath}
\usepackage{cite}
\usepackage{amsmath}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{array}
\usepackage{longtable}
\usepackage[hidelinks]{hyperref}
\providecommand{\tightlist}{\setlength{\itemsep}{0pt}\setlength{\parskip}{0pt}}
\begin{document}
\title{%TITLE%}
\author{\IEEEauthorblockN{Anonymous authors}\IEEEauthorblockA{Withheld for double-blind review}}
\maketitle
\begin{abstract}
%ABSTRACT%
\end{abstract}
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("name", nargs="?", default="paper")
    ap.add_argument("--abstract-words", type=int, default=200)
    ap.add_argument("--pad-words", type=int, default=0, help="참고문헌 앞에 채움 글을 더해 여유 분량을 잰다")
    a = ap.parse_args()
    related = (PAPER / "02-related-work.md").read_text()
    rel_body, _, refs = related.partition("## References")
    parts = [(PAPER / "01-introduction.md").read_text(), rel_body] + \
            [(PAPER / f).read_text() for f in ("03-method.md", "04-results.md", "05-discussion.md")]
    merged = "\n\n".join(p.strip() for p in parts)
    problems = citation_order(merged)
    body = section(hoist_figures(merged))
    gen = gentables()
    missing = [lab for lab in GENERATED.values() if lab not in gen]
    if missing:
        sys.exit(f"build/tables.tex 에 {missing} 가 없다 — make_tables.py 를 먼저 돌릴 것")
    body = re.sub(r"\\GENTABLE\{(.*?)\}", lambda m: gen[m.group(1)], body)
    abs_md = PAPER / "00-abstract.md"
    abstract = (pandoc(re.sub(r"^## Abstract\s*", "", abs_md.read_text())) if abs_md.exists()
                else filler(a.abstract_words))
    decl_md = PAPER / "06-declarations.md"
    # 저널 양식: 선언부는 참고문헌 뒤에 둔다. 번호 없는 절로 넣는다.
    decl = ("\n\n" + pandoc(re.sub(r"^## (.+)$", r"## \1 {-}", decl_md.read_text(), flags=re.M),
                             "--shift-heading-level-by=-1") if decl_md.exists() else "")
    tex = (PREAMBLE.replace("%TITLE%", TITLE).replace("%ABSTRACT%", abstract)
           + body + ("\n\n" + filler(a.pad_words) + "\n\n" if a.pad_words else "") + bibliography(refs)
           + decl + "\n\\end{document}\n")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{a.name}.tex").write_text(tex)
    r = subprocess.run(["tectonic", "--keep-logs", "--keep-intermediates", f"{a.name}.tex"],
                       cwd=OUT, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-4000:], file=sys.stderr)
        sys.exit(r.returncode)
    log = (OUT / f"{a.name}.log").read_text(errors="replace")
    for w in sorted(set(re.findall(r"^(Overfull \\hbox.*|LaTeX Warning: (?:Reference|Citation).*)$", log, flags=re.M))):
        print("경고:", w)
    info = subprocess.run(["pdfinfo", str(OUT / f"{a.name}.pdf")], capture_output=True, text=True, check=True).stdout
    print(OUT / f"{a.name}.pdf", "pages", re.search(r"Pages:\s+(\d+)", info).group(1))
    # 참조 검사: 번호 불일치(.aux), 첫 인용 순서, 미해결 참조(로그의 undefined 와 PDF 본문의 ??).
    aux = OUT / f"{a.name}.aux"
    problems += numbering(aux.read_text(errors="replace")) if aux.exists() else [f"{aux.name} 이 없어 번호를 대조하지 못했다"]
    undefined = sorted(set(re.findall(r"^LaTeX Warning: (?:Reference|Citation) `([^']+)' on page", log, flags=re.M)))
    problems += [f"미해결 참조·인용: {u}" for u in undefined]
    if shutil.which("pdftotext"):
        text = subprocess.run(["pdftotext", str(OUT / f"{a.name}.pdf"), "-"], capture_output=True, text=True, check=True).stdout
        if text.count("??"):
            problems.append(f"PDF 본문에 ?? 가 {text.count('??')}곳 있다")
        print("PDF 본문의 ?? 수:", text.count("??"))
    print("참조 검사:", "이상 없음" if not problems else f"{len(problems)}건")
    for pr in problems:
        print("  -", pr)
    if problems:
        sys.exit(1)


if __name__ == "__main__":
    if not shutil.which("pandoc") or not shutil.which("tectonic"):
        sys.exit("pandoc 과 tectonic 이 필요하다")
    main()
