"""절별 원고(paper/0*.md, 선언부 06 포함)를 합본 md로 묶고 pandoc으로 docx를 만든다.

사용: python3 build/merge.py [날짜표시]
출력: build/out/paper.md, build/out/paper.docx (깃에 올리지 않음)
"""
import pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAPER = ROOT / "paper"
OUT = ROOT / "build" / "out"
TITLE = "Auditing a Slurm MCP Tool That LLM Agents Call: A Single-Cluster, Single-Model Case Study"


def main() -> None:
    stamp = sys.argv[1] if len(sys.argv) > 1 else "working draft"
    parts = [f'---\ntitle: "{TITLE}"\nsubtitle: "Sections I to V, {stamp}"\n---\n']
    related = (PAPER / "02-related-work.md").read_text()
    related_body, _, refs = related.partition("## References")
    if (PAPER / "00-abstract.md").exists():
        parts.append((PAPER / "00-abstract.md").read_text().strip() + "\n")
    for name in ["01-introduction.md", None, "03-method.md", "04-results.md", "05-discussion.md"]:
        text = related_body if name is None else (PAPER / name).read_text()
        parts.append(text.strip() + "\n")
    parts.append("## References" + refs.rstrip() + "\n")
    # 선언부는 조판(build.py)과 같이 참고문헌 뒤에 둔다.
    if (PAPER / "06-declarations.md").exists():
        parts.append((PAPER / "06-declarations.md").read_text().strip() + "\n")
    OUT.mkdir(parents=True, exist_ok=True)
    md = OUT / "paper.md"
    md.write_text("\n".join(parts))
    subprocess.run(["pandoc", str(md), "-o", str(OUT / "paper.docx"),
                    f"--resource-path={PAPER}"], check=True)
    print(md, OUT / "paper.docx")


if __name__ == "__main__":
    main()
